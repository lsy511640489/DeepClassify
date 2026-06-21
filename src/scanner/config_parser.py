"""配置文件解析 — 从构建/依赖文件中提取结构化信息。"""

from __future__ import annotations

import json
import re
from pathlib import Path


def parse_package_json(path: Path) -> dict:
    """解析 package.json 提取依赖和脚本。"""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {
            "name": data.get("name", ""),
            "dependencies": list(data.get("dependencies", {}).keys()),
            "dev_dependencies": list(data.get("devDependencies", {}).keys()),
            "scripts": list(data.get("scripts", {}).keys()),
        }
    except Exception:
        return {}


def parse_pyproject_toml(path: Path) -> dict:
    """解析 pyproject.toml 提取 Python 依赖。"""
    deps: list[str] = []
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
        in_deps = False
        for line in content.split("\n"):
            line = line.strip()
            if line.startswith("dependencies") and "=" in line:
                in_deps = True
                continue
            if in_deps:
                if line.startswith("[") or line.startswith("["):
                    break
                match = re.match(r'"([^"]+)"', line)
                if match:
                    deps.append(match.group(1))
    except Exception:
        pass
    return {"dependencies": deps}


def parse_requirements_txt(path: Path) -> list[str]:
    """解析 requirements.txt 提取依赖名。"""
    deps: list[str] = []
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").split("\n"):
            line = line.strip().split("#")[0].strip()
            if line and not line.startswith("-") and not line.startswith("git+"):
                # 提取包名（去掉版本约束）
                match = re.match(r"([a-zA-Z0-9_.-]+)", line)
                if match:
                    deps.append(match.group(1).lower())
    except Exception:
        pass
    return deps


def parse_cmake(path: Path) -> dict:
    """解析 CMakeLists.txt 提取项目名和 targets。"""
    result: dict[str, str | list] = {"project_name": "", "targets": []}
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
        pm = re.search(r'project\s*\(\s*(\w+)', content, re.IGNORECASE)
        if pm:
            result["project_name"] = pm.group(1)
        # 提取 add_executable / add_library targets
        for m in re.finditer(r'add_(executable|library)\s*\(\s*(\w+)', content, re.IGNORECASE):
            if m.group(2) not in result["targets"]:
                result["targets"].append(m.group(2))
    except Exception:
        pass
    return result


def parse_makefile(path: Path) -> list[str]:
    """解析 Makefile 提取 targets。"""
    targets: list[str] = []
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").split("\n"):
            match = re.match(r"^(\w[\w.-]*)\s*:.*", line)
            if match and not match.group(1).startswith("."):
                targets.append(match.group(1))
    except Exception:
        pass
    return targets


def parse_ioc(path: Path) -> dict:
    """解析 STM32 .ioc 文件提取 MCU 信息。"""
    info: dict[str, str] = {}
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
        for key in ["Mcu.Name", "Mcu.Family", "ProjectManager.TargetToolchain"]:
            match = re.search(rf"{key}=(.+)", content)
            if match:
                info[key.split(".")[-1]] = match.group(1).strip()
    except Exception:
        pass
    return info


def extract_dependencies(project_path: Path) -> list[str]:
    """从所有配置文件中收集依赖列表。"""
    all_deps: set[str] = set()

    for fname, parser in [
        ("package.json", lambda p: [*parse_package_json(p).get("dependencies", []),
                                     *parse_package_json(p).get("dev_dependencies", [])]),
        ("requirements.txt", lambda p: parse_requirements_txt(p)),
        ("pyproject.toml", lambda p: parse_pyproject_toml(p).get("dependencies", [])),
    ]:
        fpath = project_path / fname
        if fpath.exists():
            all_deps.update(parser(fpath))

    return sorted(all_deps)
