"""初始化脚本 — 创建 data/ 目录结构并初始化数据库。"""

from __future__ import annotations

import sys
from pathlib import Path

# 将项目根目录加入 path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.config import load_config
from src.utils.file_utils import ensure_dir
from src.utils.logging import get_logger, setup_logging

logger = get_logger("setup")


def create_directory_structure() -> None:
    """创建所有必需的目录。"""
    config = load_config()
    watch = config["watch"]
    storage = config["storage"]

    dirs = [
        watch["inbox_path"],
        storage["projects_root"],
        storage["docs_root"],
        storage["vectordb_path"],
        "data/logs",
    ]

    for d in dirs:
        ensure_dir(d)
        logger.info(f"  创建目录: {d}")

    # 确保 .gitkeep 存在
    gitkeep = Path("data/.gitkeep")
    if not gitkeep.exists():
        gitkeep.touch()


def init_database() -> None:
    """初始化 SQLite 数据库（创建所有表）。"""
    from src.storage.database import init_db

    init_db()
    logger.info("  数据库初始化完成")


def main() -> None:
    setup_logging(verbose=True)
    logger.info("=== DeepClassify 初始化 ===")
    logger.info("[1/2] 创建目录结构...")
    create_directory_structure()
    logger.info("[2/2] 初始化数据库...")
    init_database()
    logger.info("=== 初始化完成 ===")
    logger.info("运行 'make start' 启动服务")


if __name__ == "__main__":
    main()
