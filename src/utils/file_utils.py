"""文件操作工具函数。"""

from __future__ import annotations

import shutil
from pathlib import Path


def ensure_dir(path: str | Path) -> Path:
    """确保目录存在，不存在则创建。"""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def safe_move(src: str | Path, dst: str | Path) -> Path:
    """安全移动文件/目录（先拷贝再删除，跨磁盘兼容）。"""
    src_path = Path(src)
    dst_path = Path(dst)

    if not src_path.exists():
        raise FileNotFoundError(f"源路径不存在: {src_path}")

    ensure_dir(dst_path.parent)

    if src_path.is_dir():
        shutil.copytree(src_path, dst_path, dirs_exist_ok=True)
        shutil.rmtree(src_path)
    else:
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_path, dst_path)
        src_path.unlink()

    return dst_path


def get_dir_size(path: str | Path) -> int:
    """计算目录总大小（字节）。"""
    total = 0
    for f in Path(path).rglob("*"):
        if f.is_file():
            total += f.stat().st_size
    return total


def count_files(path: str | Path, extensions: list[str] | None = None) -> int:
    """统计目录下文件数量，可选过滤扩展名。"""
    count = 0
    for f in Path(path).rglob("*"):
        if f.is_file():
            if extensions:
                if f.suffix in extensions:
                    count += 1
            else:
                count += 1
    return count


def is_empty_dir(path: str | Path) -> bool:
    """判断目录是否为空。"""
    p = Path(path)
    if not p.exists() or not p.is_dir():
        return True
    return not any(p.iterdir())


def read_file_safe(path: str | Path, max_lines: int = 200) -> str:
    """安全读取文本文件（限制行数，防止大文件内存溢出）。"""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = []
            for i, line in enumerate(f):
                if i >= max_lines:
                    lines.append(f"\n... (文件过长，仅展示前 {max_lines} 行)")
                    break
                lines.append(line)
            return "".join(lines)
    except Exception:
        return f"[无法读取: {path}]"
