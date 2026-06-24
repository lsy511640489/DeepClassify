"""DeepClassify 应用入口 — 启动 API 服务器 + 文件监听。

支持两种运行方式:
  1. python -m src.main        (开发模式, 相对导入)
  2. PyInstaller backend.exe    (独立exe, 绝对导入)
"""

from __future__ import annotations

import sys

# 处理 PyInstaller 打包后 __package__ 为空导致的相对导入失败
if __package__ is None:
    # 将 src/ 所在目录加入 sys.path，使 src 包可被绝对导入
    from pathlib import Path
    _entry_dir = Path(__file__).resolve().parent.parent
    if str(_entry_dir) not in sys.path:
        sys.path.insert(0, str(_entry_dir))
    from src.api.server import app
    from src.utils.config import get_config, load_config
else:
    from .api.server import app
    from .utils.config import get_config, load_config

import uvicorn


def main() -> None:
    """启动 DeepClassify 服务。"""
    load_config()
    config = get_config()
    api_config = config["api"]

    # 直接传 app 对象，兼容 PyInstaller (避免模块字符串查找失败)
    uvicorn.run(
        app,
        host=api_config["host"],
        port=api_config["port"],
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
