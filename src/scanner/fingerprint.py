"""工程指纹 — 聚合所有扫描信息为 ProjectFingerprint。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..utils.file_utils import get_dir_size, read_file_safe
from .config_parser import (
    extract_dependencies,
    parse_cmake,
    parse_ioc,
    parse_makefile,
    parse_package_json,
    parse_pyproject_toml,
)
from .framework_detector import detect_frameworks
from .language_detector import analyze_languages


@dataclass
class ProjectFingerprint:
    name: str
    total_files: int
    total_size_bytes: int
    total_code_lines: int
    tree_depth: int
    language_distribution: dict[str, int]
    frameworks: list[str]
    build_systems: list[str]
    dependencies: list[str]
    key_files: list[dict]           # [{"path": "...", "type": "..."}]
    key_directories: list[str]
    readme_summary: str | None
    source_samples: list[dict]       # [{"path": "...", "content": "前200行..."}]


async def generate_fingerprint(project_path: Path) -> ProjectFingerprint:
    """扫描工程目录，生成结构化指纹。"""
    path = Path(project_path)

    # 文件统计
    all_files = [f for f in path.rglob("*") if f.is_file()]
    total_files = len(all_files)
    total_size = get_dir_size(path)

    # 语言分布
    lang_dist = analyze_languages(path)

    # 代码行数
    code_lines = sum(lang_dist.values())

    # 目录深度
    depth = _calc_depth(path)

    # 构建系统
    build_systems = _detect_build_systems(path)

    # 依赖
    dependencies = extract_dependencies(path)

    # 框架
    frameworks = detect_frameworks(path, dependencies)

    # 关键文件
    key_files = _extract_key_files(path, build_systems)

    # 关键目录
    key_dirs = _extract_key_dirs(path)

    # README 摘要
    readme = _extract_readme(path)

    # 源码样本（用于 LLM 分类）
    source_samples = _extract_source_samples(path)

    return ProjectFingerprint(
        name=path.name,
        total_files=total_files,
        total_size_bytes=total_size,
        total_code_lines=code_lines,
        tree_depth=depth,
        language_distribution=lang_dist,
        frameworks=frameworks,
        build_systems=build_systems,
        dependencies=dependencies,
        key_files=key_files,
        key_directories=key_dirs,
        readme_summary=readme,
        source_samples=source_samples,
    )


def _calc_depth(path: Path) -> int:
    max_depth = 0
    for f in path.rglob("*"):
        if f.is_dir():
            rel = f.relative_to(path)
            max_depth = max(max_depth, len(rel.parts))
    return max_depth


def _detect_build_systems(path: Path) -> list[str]:
    bs: list[str] = []
    if (path / "CMakeLists.txt").exists():
        bs.append("CMake")
    if any(path.glob("Makefile*")) or any(path.glob("makefile*")):
        bs.append("Makefile")
    if (path / "package.json").exists():
        bs.append("npm")
    if (path / "pyproject.toml").exists() or (path / "setup.py").exists():
        bs.append("pip/uv")
    if (path / "platformio.ini").exists():
        bs.append("PlatformIO")
    if (path / "Cargo.toml").exists():
        bs.append("Cargo")
    if (path / "go.mod").exists():
        bs.append("Go Modules")
    if (path / "pom.xml").exists():
        bs.append("Maven")
    if any(path.glob("build.gradle*")):
        bs.append("Gradle")
    if (path / "meson.build").exists():
        bs.append("Meson")
    return bs


def _extract_key_files(path: Path, build_systems: list[str]) -> list[dict]:
    """收集关键文件信息。"""
    key_files: list[dict] = []

    patterns: list[tuple[str, str]] = [
        ("README.md", "documentation"),
        ("CMakeLists.txt", "build_config"),
        ("Makefile", "build_config"),
        ("package.json", "web_config"),
        ("pyproject.toml", "python_config"),
        ("requirements.txt", "python_deps"),
        ("platformio.ini", "embedded_config"),
        ("*.ioc", "stm32_config"),
        ("*.xpr", "vivado_project"),
        ("sdkconfig", "esp32_config"),
        ("Cargo.toml", "rust_config"),
        ("go.mod", "go_config"),
        ("Dockerfile", "container"),
        ("docker-compose.yml", "container"),
        (".gitignore", "vcs"),
    ]

    for pat, ftype in patterns:
        for f in path.glob(pat):
            if f.is_file():
                key_files.append({"path": str(f.relative_to(path)), "type": ftype})

    return key_files


def _extract_key_dirs(path: Path) -> list[str]:
    """识别关键目录。"""
    known_dirs = [
        "src", "lib", "include", "inc", "components", "drivers",
        "Drivers", "Core", "Middlewares", "app", "pages", "api",
        "tests", "test", "docs", "examples", "scripts", "tools",
        "config", "rtl", "tb", "sim", "hw", "sw", "firmware",
    ]
    found = []
    for d in known_dirs:
        if (path / d).is_dir():
            found.append(d)
    return found


def _extract_readme(path: Path) -> str | None:
    """提取 README 首段摘要。"""
    for readme_name in ["README.md", "README.rst", "README.txt", "readme.md"]:
        rp = path / readme_name
        if rp.exists():
            content = read_file_safe(rp, max_lines=30)
            # 提取第一段有效文本
            lines = content.split("\n")
            meaningful = []
            for line in lines:
                line = line.strip()
                if line and not line.startswith("#") and not line.startswith("!["):
                    meaningful.append(line)
                    if len(" ".join(meaningful)) > 200:
                        break
            return " ".join(meaningful)[:300] if meaningful else None
    return None


def _extract_source_samples(path: Path, max_files: int = 5) -> list[dict]:
    """提取关键源文件样本（用于 LLM 分析）。"""
    priority_exts = [".c", ".cpp", ".py", ".ts", ".js", ".v", ".vhd", ".go", ".rs"]
    samples: list[dict] = []

    for ext in priority_exts:
        for f in path.rglob(f"*{ext}"):
            # 跳过第三方库
            parts = f.parts
            skip = {"node_modules", ".venv", "venv", "build", "dist", ".git",
                    "Drivers", "Middlewares", "target", "__pycache__"}
            if any(p in skip for p in parts):
                continue

            content = read_file_safe(f, max_lines=200)
            if content and len(content) > 20:  # 至少有内容
                samples.append({
                    "path": str(f.relative_to(path)),
                    "content": content,
                })
                if len(samples) >= max_files:
                    return samples

    return samples
