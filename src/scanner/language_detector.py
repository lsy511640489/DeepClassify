"""编程语言检测 — 基于文件扩展名 + 内容特征。"""

from __future__ import annotations

from pathlib import Path

# 扩展名 → 语言映射
EXT_LANG: dict[str, str] = {
    ".c": "C", ".h": "C",
    ".cpp": "C++", ".cc": "C++", ".cxx": "C++", ".hpp": "C++", ".hxx": "C++",
    ".py": "Python", ".pyx": "Python", ".pyi": "Python",
    ".java": "Java", ".kt": "Kotlin", ".kts": "Kotlin",
    ".go": "Go",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".ts": "TypeScript", ".tsx": "TypeScript",
    ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript",
    ".vue": "Vue", ".svelte": "Svelte",
    ".swift": "Swift", ".m": "Objective-C", ".mm": "Objective-C++",
    ".v": "Verilog", ".vhdl": "VHDL", ".sv": "SystemVerilog", ".vhd": "VHDL",
    ".s": "Assembly", ".asm": "Assembly", ".S": "Assembly",
    ".cs": "C#", ".fs": "F#",
    ".ino": "Arduino", ".pde": "Processing",
    ".dart": "Dart",
    ".lua": "Lua",
    ".r": "R",
    ".jl": "Julia",
    ".zig": "Zig",
    ".nim": "Nim",
    ".scala": "Scala",
    ".sh": "Shell", ".bash": "Shell", ".zsh": "Shell",
    ".ps1": "PowerShell",
    ".bat": "Batch", ".cmd": "Batch",
    ".cmake": "CMake",
    ".html": "HTML", ".htm": "HTML",
    ".css": "CSS", ".scss": "SCSS", ".sass": "Sass", ".less": "Less",
    ".json": "JSON", ".yaml": "YAML", ".yml": "YAML", ".toml": "TOML",
    ".xml": "XML", ".md": "Markdown", ".rst": "reStructuredText",
    ".sql": "SQL",
    ".proto": "Protobuf",
    ".dockerfile": "Dockerfile",
}

# 内容特征检测（无明确扩展名时使用）
CONTENT_PATTERNS: dict[str, list[str]] = {
    "Python": ["#!/usr/bin/env python", "#!/usr/bin/python", "import ", "from ", "def ", "class "],
    "Shell": ["#!/bin/sh", "#!/bin/bash", "#!/usr/bin/env bash"],
    "Perl": ["#!/usr/bin/perl"],
    "Makefile": [".PHONY:", "CC=", "CFLAGS="],
}


def detect_language(file_path: Path) -> str | None:
    """检测单个文件的语言。"""
    ext = file_path.suffix.lower()

    # 特殊文件名
    name = file_path.name.lower()
    if name == "makefile" or name == "gnumakefile":
        return "Makefile"
    if name == "dockerfile":
        return "Dockerfile"
    if name.startswith("cmakelists"):
        return "CMake"

    if ext in EXT_LANG:
        return EXT_LANG[ext]

    # 无扩展名 → 读首行判断
    if not ext:
        return _detect_by_content(file_path)

    return None


def _detect_by_content(file_path: Path) -> str | None:
    """通过文件内容首行检测语言。"""
    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            first_lines = "".join(f.readline() for _ in range(5))
    except Exception:
        return None

    for lang, patterns in CONTENT_PATTERNS.items():
        for pat in patterns:
            if pat in first_lines:
                return lang
    return None


def analyze_languages(project_path: Path) -> dict[str, int]:
    """扫描整个工程，返回语言分布统计。"""
    distribution: dict[str, int] = {}
    for f in project_path.rglob("*"):
        if not f.is_file():
            continue
        # 跳过隐藏目录和常见非源码目录
        parts = f.parts
        skip = {".git", ".svn", "__pycache__", "node_modules", ".venv", "venv",
                ".idea", ".vscode", "dist", "build", ".next", ".nuxt", "target"}
        if any(p in skip for p in parts):
            continue

        lang = detect_language(f)
        if lang:
            distribution[lang] = distribution.get(lang, 0) + 1

    return dict(sorted(distribution.items(), key=lambda x: x[1], reverse=True))
