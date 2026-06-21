"""轻量级异步事件总线 — 解耦各模块间的通信。"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any

from .logging import get_logger

logger = get_logger("event_bus")

# 回调类型: 异步函数，接收事件数据
Callback = Callable[[str, dict[str, Any]], Awaitable[None]]


class EventBus:
    """发布-订阅事件总线，支持异步回调。"""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[Callback]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def subscribe(self, event_type: str, callback: Callback) -> None:
        """订阅事件类型。"""
        async with self._lock:
            self._subscribers[event_type].append(callback)
        logger.debug(f"订阅事件: {event_type}")

    async def unsubscribe(self, event_type: str, callback: Callback) -> None:
        """取消订阅。"""
        async with self._lock:
            try:
                self._subscribers[event_type].remove(callback)
            except ValueError:
                pass

    async def emit(self, event_type: str, data: dict[str, Any] | None = None) -> None:
        """发布事件到所有订阅者（并发执行）。"""
        callbacks = self._subscribers.get(event_type, [])
        if not callbacks:
            logger.debug(f"事件无订阅者: {event_type}")
            return

        payload = data or {}
        logger.debug(f"发布事件: {event_type} (订阅者: {len(callbacks)})")

        tasks = []
        for cb in callbacks:
            tasks.append(asyncio.create_task(self._safe_call(cb, event_type, payload)))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _safe_call(self, cb: Callback, event_type: str, data: dict[str, Any]) -> None:
        """安全调用回调，捕获异常。"""
        try:
            await cb(event_type, data)
        except Exception:
            logger.exception(f"事件回调异常 [{event_type}]")

    def list_events(self) -> dict[str, int]:
        """列出所有已注册的事件类型及其订阅者数量。"""
        return {event: len(cbs) for event, cbs in self._subscribers.items()}


# 全局单例
_bus: EventBus | None = None


def get_event_bus() -> EventBus:
    """获取全局事件总线单例。"""
    global _bus
    if _bus is None:
        _bus = EventBus()
    return _bus


def reset_event_bus() -> None:
    """重置事件总线（测试用）。"""
    global _bus
    _bus = None
