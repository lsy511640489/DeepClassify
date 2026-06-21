"""工程管理路由 — CRUD 操作。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ...storage.database import get_session
from ...storage.repository import (
    delete_project,
    get_document,
    get_project,
    get_project_with_relations,
    list_projects,
    update_project_status,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("")
async def list_projects_route(
    status: str | None = Query(None, description="按状态筛选: ready / processing / error"),
    category: str | None = Query(None, description="按一级分类筛选"),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    order_by: str = Query("created_at"),
    session: AsyncSession = Depends(get_session),
):
    """获取工程列表（分页 + 筛选）。"""
    projects = await list_projects(
        session, status=status, category_l1=category, offset=offset, limit=limit, order_by=order_by
    )

    return {
        "items": [
            {
                "id": p.id,
                "name": p.name,
                "status": p.status,
                "created_at": p.created_at.isoformat() if p.created_at else None,
                "updated_at": p.updated_at.isoformat() if p.updated_at else None,
            }
            for p in projects
        ],
        "offset": offset,
        "limit": limit,
        "count": len(projects),
    }


@router.get("/{project_id}")
async def get_project_route(
    project_id: str,
    session: AsyncSession = Depends(get_session),
):
    """获取工程详情（含元数据、分类、标签）。"""
    p = await get_project_with_relations(session, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")

    classification = None
    for c in (p.classifications or []):
        if c.is_current:
            classification = c
            break

    return {
        "id": p.id,
        "name": p.name,
        "original_path": p.original_path,
        "stored_path": p.stored_path,
        "status": p.status,
        "error_message": p.error_message,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
        "metadata": {
            "languages": p.metadata_.languages if p.metadata_ else None,
            "frameworks": p.metadata_.frameworks if p.metadata_ else None,
            "file_count": p.metadata_.file_count if p.metadata_ else None,
        } if p.metadata_ else None,
        "classification": {
            "path": classification.taxonomy_path if classification else None,
            "confidence": classification.confidence if classification else None,
            "method": classification.method if classification else None,
            "reasoning": classification.reasoning if classification else None,
        } if classification else None,
        "tags": [t.name for t in (p.tags or [])],
    }


@router.get("/{project_id}/doc")
async def get_project_doc_route(
    project_id: str,
    session: AsyncSession = Depends(get_session),
):
    """获取工程的 Markdown 文档。"""
    doc = await get_document(session, project_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    return {
        "project_id": doc.project_id,
        "content": doc.content,
        "summary": doc.summary,
        "generated_at": doc.generated_at.isoformat() if doc.generated_at else None,
        "version": doc.version,
    }


@router.post("/{project_id}/reclassify")
async def reclassify_project_route(
    project_id: str,
    session: AsyncSession = Depends(get_session),
):
    """重新分类工程。"""
    p = await get_project(session, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")

    await update_project_status(session, project_id, "detected")

    from ...utils.event_bus import get_event_bus

    bus = get_event_bus()
    await bus.emit("project.reclassify", {"project_id": project_id})

    return {"status": "queued", "project_id": project_id}


@router.delete("/{project_id}")
async def delete_project_route(
    project_id: str,
    session: AsyncSession = Depends(get_session),
):
    """删除工程及其所有关联数据。"""
    deleted = await delete_project(session, project_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="工程不存在")
    return {"status": "deleted", "project_id": project_id}
