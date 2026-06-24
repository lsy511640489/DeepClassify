"""FastAPI 应用 — 路由注册、WebSocket、生命周期管理。"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from ..utils.event_bus import get_event_bus
from ..utils.logging import get_logger, setup_logging
from .middleware import RequestLoggingMiddleware, setup_middleware
from .routes import chat, knowledge, projects, search, system, taxonomy

logger = get_logger("server")

# WebSocket 连接池
_ws_clients: set[WebSocket] = set()


async def _auto_init() -> None:
    """首次运行自动初始化：创建数据目录 + 数据库表。"""
    from pathlib import Path

    from ..utils.config import get_config
    from ..storage.database import init_db_async

    config = get_config()

    # 确保数据目录存在
    dirs = [
        config["watch"]["inbox_path"],
        config["storage"]["projects_root"],
        config["storage"]["docs_root"],
        config["storage"]["vectordb_path"],
        "data/logs",
    ]
    for d in dirs:
        Path(d).mkdir(parents=True, exist_ok=True)

    # 初始化数据库表（幂等，已存在则跳过）
    try:
        await init_db_async()
    except Exception:
        logger.exception("数据库初始化失败")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期 — 启动 Watcher / 关闭清理。"""
    # === 启动 ===
    setup_logging()
    logger.info("DeepClassify 服务启动中...")

    # 首次运行自动初始化（创建数据目录 + 数据库表）
    await _auto_init()

    # 启动文件监听
    try:
        loop = asyncio.get_running_loop()
        from ..watch_service.watcher import start_watcher

        app.state.watcher = start_watcher(loop)
    except Exception:
        logger.exception("Watcher 启动失败")

    # 注册事件 → WebSocket 转发
    bus = get_event_bus()
    for evt in ("project.detected", "project.scan_start", "project.scan_done",
                 "project.classify_start", "project.classify_done",
                 "project.doc_start", "project.doc_done",
                 "project.index_start", "project.index_done",
                 "project.ready", "project.error", "project.reclassify"):
        await bus.subscribe(evt, _broadcast_to_ws)

    # 注册管道处理器（工程自动处理链路）
    from ..pipeline import register_pipeline_handlers
    await register_pipeline_handlers()

    logger.info("DeepClassify 服务已就绪")
    yield

    # === 关闭 ===
    logger.info("DeepClassify 服务关闭中...")
    if hasattr(app.state, "watcher"):
        from ..watch_service.watcher import stop_watcher

        stop_watcher(app.state.watcher)
    from ..storage.database import close_db

    await close_db()
    logger.info("DeepClassify 服务已关闭")


def create_app() -> FastAPI:
    """创建 FastAPI 应用实例。"""
    app = FastAPI(
        title="DeepClassify",
        description="本地代码工程管理 Agent — 拖入工程，自动分类、生成文档、RAG 检索",
        version="0.1.0",
        lifespan=lifespan,
    )

    # 中间件
    setup_middleware(app)
    app.add_middleware(RequestLoggingMiddleware)

    # 注册路由
    app.include_router(system.router, prefix="/api/v1")
    app.include_router(projects.router, prefix="/api/v1")
    app.include_router(search.router, prefix="/api/v1")
    app.include_router(taxonomy.router, prefix="/api/v1")
    app.include_router(chat.router, prefix="/api/v1")
    app.include_router(knowledge.router, prefix="/api/v1")

    # WebSocket
    @app.websocket("/ws")
    async def websocket_endpoint(ws: WebSocket):
        await ws.accept()
        _ws_clients.add(ws)
        logger.info(f"WebSocket 客户端连接 (总数: {len(_ws_clients)})")
        try:
            while True:
                await ws.receive_text()  # 保持连接，接收客户端心跳
        except WebSocketDisconnect:
            _ws_clients.discard(ws)
            logger.info(f"WebSocket 客户端断开 (总数: {len(_ws_clients)})")

    return app


async def _broadcast_to_ws(event_type: str, data: dict) -> None:
    """将事件广播到所有 WebSocket 客户端。"""
    import json as _json

    message = _json.dumps(
        {"event": event_type, "data": data}, ensure_ascii=False, default=str
    )
    dead: set[WebSocket] = set()
    for ws in _ws_clients:
        try:
            await ws.send_text(message)
        except Exception:
            dead.add(ws)
    _ws_clients.difference_update(dead)


app = create_app()
