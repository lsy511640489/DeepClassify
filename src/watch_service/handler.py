"""工程检测处理器 — 新工程事件入口。"""

from __future__ import annotations

from pathlib import Path

from ..utils.event_bus import get_event_bus
from ..utils.logging import get_logger

logger = get_logger("handler")


async def handle_new_project(path: Path) -> None:
    """处理新检测到的工程目录。"""
    event_bus = get_event_bus()
    await event_bus.emit(
        "project.detected",
        {
            "name": path.name,
            "original_path": str(path.resolve()),
            "stored_path": "",  # 归档后在 pipeline 中填写
        },
    )
    logger.info(f"已发布 project.detected 事件: {path.name}")
