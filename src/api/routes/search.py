"""搜索路由 — RAG 语义 + 关键词混合搜索。"""

from __future__ import annotations

from fastapi import APIRouter, Query
from pydantic import BaseModel

from ...rag_engine.retriever import search as rag_search

router = APIRouter(prefix="/search", tags=["search"])


class SearchRequest(BaseModel):
    query: str
    top_k: int = 10


@router.post("")
async def search(req: SearchRequest):
    """RAG 混合搜索 — 语义 + 关键词。"""
    import time
    start = time.monotonic()

    results = await rag_search(req.query, top_k=req.top_k)

    elapsed_ms = round((time.monotonic() - start) * 1000)
    return {
        "results": results,
        "total": len(results),
        "search_time_ms": elapsed_ms,
    }


@router.get("/suggestions")
async def suggestions(q: str = Query(..., min_length=1)):
    """搜索建议 / 自动补全（基于已有工程名称和关键词）。"""
    from ...storage.database import get_session_factory
    from sqlalchemy import text

    factory = get_session_factory()
    async with factory() as session:
        # 从工程名和文档摘要中获取建议
        result = await session.execute(
            text(
                "SELECT DISTINCT p.name FROM projects p "
                "WHERE p.name LIKE :q OR p.id IN ("
                "  SELECT sc.project_id FROM search_chunks sc "
                "  WHERE sc.chunk_text LIKE :q2"
                ") LIMIT 8"
            ),
            {"q": f"%{q}%", "q2": f"%{q}%"},
        )
        names = [row[0] for row in result.fetchall()]
    return {"suggestions": names}
