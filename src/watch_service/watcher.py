"""文件监听服务 — 监听 inbox 目录，检测新工程。"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from ..utils.config import get_config
from ..utils.event_bus import get_event_bus
from ..utils.logging import get_logger
from .handler import handle_new_project
from .validator import is_valid_project

logger = get_logger("watcher")

# 防抖定时器字典: path -> asyncio.Task
_debounce_tasks: dict[str, asyncio.Task[Any]] = {}


class InboxHandler(FileSystemEventHandler):
    """watchdog 事件处理器，监听目录创建事件。"""

    def __init__(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop
        super().__init__()

    def on_created(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            path = event.src_path
            logger.info(f"检测到新目录: {path}")
            # 跨线程调度协程
            asyncio.run_coroutine_threadsafe(self._on_new_dir(path), self._loop)

    async def _on_new_dir(self, path: str) -> None:
        """处理新目录 — 带防抖逻辑。"""
        # 取消同一路径的旧定时器
        if path in _debounce_tasks:
            _debounce_tasks[path].cancel()

        debounce = get_config()["watch"]["debounce_seconds"]

        # 创建新的防抖任务
        async def _debounced() -> None:
            await asyncio.sleep(debounce)
            await self._process(path)

        _debounce_tasks[path] = asyncio.create_task(_debounced())

    async def _process(self, path: str) -> None:
        """防抖结束后处理目录。"""
        _debounce_tasks.pop(path, None)

        p = Path(path)
        if not p.exists():
            logger.warning(f"目录已不存在: {path}")
            return

        if not is_valid_project(p):
            logger.info(f"跳过非工程目录: {path}")
            return

        logger.info(f"有效工程目录: {path}，开始处理")
        await handle_new_project(p)


def start_watcher(loop: asyncio.AbstractEventLoop) -> Observer:
    """启动文件监听服务。"""
    config = get_config()
    inbox_path = Path(config["watch"]["inbox_path"])

    # 确保 inbox 存在
    inbox_path.mkdir(parents=True, exist_ok=True)

    handler = InboxHandler(loop)
    observer = Observer()
    observer.schedule(handler, str(inbox_path), recursive=False)
    observer.start()

    logger.info(f"监听服务已启动: {inbox_path}")
    return observer


def stop_watcher(observer: Observer) -> None:
    """停止文件监听服务。"""
    observer.stop()
    observer.join(timeout=5)
    logger.info("监听服务已停止")
