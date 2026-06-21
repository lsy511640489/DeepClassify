"""系统路由 — 健康检查、统计、索引管理。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ...storage.database import get_session
from ...storage.repository import get_stats
from ...utils.event_bus import get_event_bus

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health")
async def health():
    """健康检查 — 返回服务状态、已注册事件、向量库状态。"""
    from ...rag_engine.vector_store import get_count
    bus = get_event_bus()
    return {
        "status": "ok",
        "version": "0.1.0",
        "registered_events": bus.list_events(),
        "vectordb_chunks": get_count(),
    }


@router.get("/stats")
async def stats(session: AsyncSession = Depends(get_session)):
    """获取仪表盘统计信息。"""
    return await get_stats(session)


@router.post("/reindex")
async def reindex():
    """重建所有工程的搜索索引。"""
    from ...rag_engine.indexer import reindex_all
    result = await reindex_all()
    return {"status": "ok", **result}
