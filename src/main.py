"""DeepClassify 应用入口 — 启动 API 服务器 + 文件监听。"""

from __future__ import annotations

import uvicorn

from .api.server import app
from .utils.config import get_config, load_config


def main() -> None:
    """启动 DeepClassify 服务。"""
    load_config()
    config = get_config()
    api_config = config["api"]

    uvicorn.run(
        "src.api.server:app",
        host=api_config["host"],
        port=api_config["port"],
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
