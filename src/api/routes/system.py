"""系统路由 — 健康检查、统计、索引管理、文件浏览。"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ...storage.database import get_session
from ...storage.repository import get_stats
from ...utils.event_bus import get_event_bus

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health")
async def health():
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
    return await get_stats(session)


@router.post("/reindex")
async def reindex():
    from ...rag_engine.indexer import reindex_all
    result = await reindex_all()
    return {"status": "ok", **result}


@router.get("/browse")
async def browse_fs(path: str = Query(default="")):
    """浏览文件系统目录，供前端文件夹选择器使用。"""
    if not path:
        # 返回 Windows 驱动器列表
        drives = []
        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            p = f"{letter}:\\"
            if os.path.exists(p):
                drives.append({"name": p, "path": p, "type": "drive"})
        # 加上常用位置
        home = str(Path.home())
        desktop = os.path.join(home, "Desktop")
        return {
            "current": "",
            "parent": None,
            "items": drives + [
                {"name": "桌面", "path": desktop, "type": "shortcut"},
                {"name": "用户目录", "path": home, "type": "shortcut"},
            ],
        }

    p = Path(path)
    if not p.exists():
        return {"current": path, "parent": str(p.parent) if p.parent != p else "", "items": [], "error": "路径不存在"}

    if not p.is_dir():
        p = p.parent

    items = []
    try:
        for entry in sorted(p.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower())):
            if entry.name.startswith(".") or entry.name.startswith("$"):
                continue
            try:
                is_dir = entry.is_dir()
            except OSError:
                continue
            items.append({
                "name": entry.name,
                "path": str(entry.resolve()),
                "type": "dir" if is_dir else "file",
            })
    except PermissionError:
        pass

    parent = str(p.parent) if p.parent != p else ""
    return {"current": str(p.resolve()), "parent": parent, "items": items}


# LLM 配置
from pydantic import BaseModel
from .chat import get_llm_config, set_llm_config


class LlmConfigRequest(BaseModel):
    provider: str = "deepseek"
    api_key: str = ""
    model: str = "deepseek-chat"
    base_url: str = "https://api.deepseek.com"


@router.get("/llm-config")
async def get_llm_config_route():
    cfg = get_llm_config()
    return {
        "provider": cfg.get("provider", "deepseek"),
        "api_key": cfg.get("api_key", ""),
        "model": cfg.get("model", "deepseek-chat"),
        "base_url": cfg.get("base_url", "https://api.deepseek.com"),
    }


@router.put("/llm-config")
async def set_llm_config_route(req: LlmConfigRequest):
    set_llm_config(req.model_dump())
    return {"status": "ok"}


@router.post("/reset-vectors")
async def reset_vectors():
    """清空向量库并重建索引。"""
    from ...rag_engine.vector_store import clear_all
    count = clear_all()
    from ...rag_engine.indexer import reindex_all
    result = await reindex_all()
    return {"status": "ok", "cleared_vectors": count, **result}
