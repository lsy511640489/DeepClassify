"""日志模块 — 统一的日志配置和获取。"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

# 项目根目录
if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent
else:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# 全局 logger 缓存
_loggers: dict[str, logging.Logger] = {}

# 是否已初始化根 logger
_initialized: bool = False


def setup_logging(
    level: int = logging.INFO,
    log_file: str | Path | None = None,
    verbose: bool = False,
) -> None:
    """初始化全局日志配置。"""
    global _initialized

    if verbose:
        level = logging.DEBUG

    fmt = logging.Formatter(
        "[%(asctime)s] %(levelname)-7s %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )

    root = logging.getLogger("deepclassify")
    root.setLevel(level)
    root.handlers.clear()

    # 控制台输出
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(level)
    console.setFormatter(fmt)
    root.addHandler(console)

    # 文件输出（可选）
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(level)
        file_handler.setFormatter(fmt)
        root.addHandler(file_handler)

    _initialized = True


def get_logger(name: str) -> logging.Logger:
    """获取命名 logger（自动添加 deepclassify 前缀）。"""
    if name not in _loggers:
        _loggers[name] = logging.getLogger(f"deepclassify.{name}")
    return _loggers[name]


def is_initialized() -> bool:
    """检查日志是否已初始化。"""
    return _initialized
