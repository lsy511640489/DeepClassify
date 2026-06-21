"""知识图谱路由 — 工程节点按分类着色。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ...storage.database import get_session
from ...storage.models import Classification, Project

router = APIRouter(prefix="/knowledge", tags=["knowledge"])

# 一级分类 → 颜色
CAT_COLORS: dict[str, str] = {
    "embedded": "#3b82f6",
    "ai-ml": "#8b5cf6",
    "web": "#22c55e",
    "mobile": "#f59e0b",
    "fpga": "#06b6d4",
    "system": "#ef4444",
    "tool": "#f97316",
    "library": "#ec4899",
    "other": "#94a3b8",
}


@router.get("/graph")
async def get_graph(session: AsyncSession = Depends(get_session)):
    """返回知识图谱：每个工程一个节点，颜色按一级分类，点击跳详情。"""
    result = await session.execute(
        select(Project)
        .options(selectinload(Project.classifications))
        .where(Project.status == "ready")
    )
    projects = result.scalars().all()

    nodes: list[dict] = []
    edges: list[dict] = []

    for p in projects:
        # 获取当前分类
        current_cls = None
        for c in (p.classifications or []):
            if c.is_current:
                current_cls = c
                break

        l1 = current_cls.category_l1 if current_cls else "other"
        color = CAT_COLORS.get(l1, "#94a3b8")

        # 文件数决定节点大小
        try:
            meta = p.metadata_
            fc = meta.file_count if meta else 0
        except Exception:
            fc = 0

        size = max(50, min(60, 48 + (fc ** 0.25) if fc > 0 else 50))

        nodes.append({
            "id": p.id,
            "label": p.name,
            "category": l1,
            "color": color,
            "size": size,
            "fileCount": fc,
        })

    return {"nodes": nodes, "edges": edges}
