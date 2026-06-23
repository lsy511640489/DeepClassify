"""知识图谱路由 — 基于 data/projects/ 下的 MD 文件。"""

from __future__ import annotations

from pathlib import Path as _Path

from fastapi import APIRouter

from ...utils.config import get_config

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
async def get_graph():
    """基于 data/projects/ 下的 MD 文件生成知识图谱。"""
    config = get_config()
    root = _Path(config["storage"]["projects_root"])

    # 查数据库获取 project_id 映射
    name_to_pid: dict[str, str] = {}
    try:
        from ...storage.database import get_session_factory
        from sqlalchemy import text
        factory = get_session_factory()
        async with factory() as session:
            result = await session.execute(text("SELECT id, name FROM projects"))
            for row in result.fetchall():
                name_to_pid[row[1]] = row[0]
    except Exception:
        pass

    nodes: list[dict] = []
    seen: set[str] = set()

    for md_file in sorted(root.rglob("*.md")):
        rel = md_file.relative_to(root)
        parts = rel.parts  # e.g. ("embedded", "stm32", "Test.md")

        l1 = parts[0] if len(parts) > 0 else "other"
        l2 = parts[1] if len(parts) > 1 else None

        name = md_file.stem
        if name in seen:
            continue
        seen.add(name)

        # 已知分类用预设色，未知分类用哈希色
        if l1 in CAT_COLORS:
            color = CAT_COLORS[l1]
        else:
            h = 0
            for c in l1: h = ((h * 31) + ord(c)) & 0xffff
            color = f"hsl({h % 360}, 65%, 55%)"

        # 文件大小决定节点半径
        try:
            size = md_file.stat().st_size
        except OSError:
            size = 0
        r = max(80, min(150, 70 + (size / 300) ** 0.35)) if size > 0 else 80

        nodes.append({
            "id": str(md_file.resolve()),
            "label": name,
            "category": l1,
            "l2": l2,
            "color": color,
            "size": round(r, 1),
            "fileCount": int(size),
            "project_id": name_to_pid.get(name, ""),
        })

    return {"nodes": nodes, "edges": []}
