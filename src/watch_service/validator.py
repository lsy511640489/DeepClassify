"""工程验证器 — 判断目录是否为有效的代码工程。"""

from __future__ import annotations

from pathlib import Path

# 源文件扩展名
SOURCE_EXTENSIONS = {
    ".c", ".h", ".cpp", ".hpp", ".cc", ".cxx", ".hxx",  # C/C++
    ".py", ".pyx",  # Python
    ".java", ".kt", ".scala",  # JVM
    ".go", ".rs", ".rb",  # Go/Rust/Ruby
    ".ts", ".tsx", ".js", ".jsx", ".mjs",  # JS/TS
    ".vue", ".svelte", ".astro",  # 前端框架
    ".swift", ".m", ".mm",  # Apple
    ".v", ".vhdl", ".sv", ".vhd",  # HDL
    ".s", ".asm", ".S",  # Assembly
    ".cs", ".fs",  # .NET
    ".ino", ".pde",  # Arduino
    ".dart",  # Flutter
    ".cmake", ".txt",  # CMake/Makefile
}

# 项目级标志文件（任一存在即视为有效工程）
PROJECT_MARKER_FILES = [
    "CMakeLists.txt", "Makefile", "makefile", "GNUmakefile",
    "package.json", "pyproject.toml", "setup.py", "requirements.txt",
    "Cargo.toml", "go.mod", "pom.xml", "build.gradle", "build.gradle.kts",
    "meson.build", "BUILD", "WORKSPACE", "platformio.ini",
    ".ioc",  # STM32 CubeMX
    ".xpr",  # Vivado
    "sdkconfig",  # ESP-IDF
    "pubspec.yaml",  # Flutter
    "composer.json", "Gemfile",  # PHP/Ruby
    "Dockerfile", "docker-compose.yml", "docker-compose.yaml",
]


def is_valid_project(path: Path) -> bool:
    """判断目录是否为有效代码工程。"""
    if not path.is_dir():
        return False

    # 跳过隐藏目录和常见非工程目录
    skip_names = {".git", ".svn", ".hg", "__pycache__", "node_modules",
                  ".venv", "venv", ".idea", ".vscode", "dist", "build",
                  ".next", ".nuxt", "target"}
    if path.name.startswith(".") or path.name in skip_names:
        return False

    # 检查是否有项目标志文件
    for marker in PROJECT_MARKER_FILES:
        if (path / marker).exists():
            return True

    # 检查是否有足够多的源文件（≥3）
    source_count = 0
    for f in path.rglob("*"):
        if f.is_file() and f.suffix in SOURCE_EXTENSIONS:
            source_count += 1
            if source_count >= 3:
                return True

    return False
