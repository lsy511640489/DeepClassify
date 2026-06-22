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

from pydantic import BaseModel

router = APIRouter(prefix="/projects", tags=["projects"])


class RegisterRequest(BaseModel):
    path: str


@router.post("/register")
async def register_project(req: RegisterRequest):
    """通过路径注册新工程（不复制代码，只分析+生成文档+索引）。"""
    from pathlib import Path
    p = Path(req.path)
    if not p.exists():
        raise HTTPException(status_code=400, detail=f"路径不存在: {req.path}")
    if not p.is_dir():
        raise HTTPException(status_code=400, detail="路径必须是文件夹")

    from ...utils.event_bus import get_event_bus
    bus = get_event_bus()
    await bus.emit("project.detected", {
        "name": p.name,
        "original_path": str(p.resolve()),
        "stored_path": "",
    })
    return {"status": "registered", "name": p.name, "path": str(p.resolve())}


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


@router.get("/docs/tree")
async def list_md_tree():
    """浏览 data/projects/ 下的 MD 文件目录树。"""
    from ...utils.config import get_config
    from pathlib import Path as _Path
    root = _Path(get_config()["storage"]["projects_root"])

    def walk(path: _Path) -> list[dict]:
        items = []
        try:
            for entry in sorted(path.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower())):
                if entry.name.startswith("."):
                    continue
                if entry.is_dir():
                    children = walk(entry)
                    if children or any(entry.rglob("*.md")):
                        items.append({"name": entry.name, "type": "dir", "children": children})
                elif entry.suffix == ".md":
                    items.append({"name": entry.name, "type": "file", "path": str(entry.resolve())})
        except PermissionError:
            pass
        return items

    return {"tree": walk(root)}


@router.get("/docs/read")
async def read_md_file(path: str = Query(...)):
    """读取指定路径的 MD 文件内容。"""
    from pathlib import Path as _Path
    p = _Path(path)
    if not p.exists() or not p.is_file():
        raise HTTPException(status_code=404, detail="文件不存在")
    content = p.read_text(encoding="utf-8")
    return {"path": str(p), "content": content}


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


class UpdateDocRequest(BaseModel):
    content: str


@router.put("/{project_id}/doc")
async def update_project_doc_route(
    project_id: str,
    req: UpdateDocRequest,
    session: AsyncSession = Depends(get_session),
):
    """更新工程的 MD 文档内容（用户手动编辑）。"""
    doc = await save_document(session, project_id, content=req.content)
    if not doc:
        raise HTTPException(status_code=404, detail="工程不存在")
    return {"status": "updated", "project_id": project_id, "version": doc.version}


@router.get("/{project_id}/doc/download")
async def download_project_doc_route(
    project_id: str,
    session: AsyncSession = Depends(get_session),
):
    """下载 MD 文档为文件。"""
    from fastapi.responses import PlainTextResponse
    doc = await get_document(session, project_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    p = await get_project(session, project_id)
    filename = (p.name if p else "project") + ".md"
    return PlainTextResponse(
        content=doc.content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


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
