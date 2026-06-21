"""数据库 — 连接管理、表创建、会话工厂。"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from ..utils.config import get_config
from ..utils.logging import get_logger
from .models import Base

logger = get_logger("database")

_engine = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _get_db_url() -> str:
    config = get_config()
    return config["storage"]["database_url"]


def get_engine():
    """获取（或创建）异步 SQLAlchemy 引擎。"""
    global _engine
    if _engine is None:
        url = _get_db_url()
        _engine = create_async_engine(url, echo=False)
        logger.info(f"数据库引擎已创建: {url}")
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """获取异步会话工厂。"""
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _session_factory


async def get_session() -> AsyncSession:  # type: ignore[empty-body]  # FastAPI 依赖注入占位
    """FastAPI 依赖：获取一个异步数据库会话。"""
    factory = get_session_factory()
    async with factory() as session:
        yield session


def init_db() -> None:
    """同步初始化数据库 — 创建所有表（在 setup 脚本中调用）。"""
    import asyncio

    from sqlalchemy import text

    async def _init() -> None:
        engine = get_engine()
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("所有数据库表已创建")
        # 启用 WAL 模式 + FTS5 全文索引
        async with engine.connect() as conn:
            await conn.execute(text("PRAGMA journal_mode=WAL"))
            await conn.execute(text("PRAGMA foreign_keys=ON"))
            # 创建 FTS5 虚拟表（用于关键词搜索）
            try:
                await conn.execute(text(
                    "CREATE VIRTUAL TABLE IF NOT EXISTS search_chunks_fts USING fts5("
                    "chunk_text, section_title, content='search_chunks', content_rowid='rowid'"
                    ")"
                ))
                # 触发器：自动同步 FTS 索引
                await conn.execute(text(
                    "CREATE TRIGGER IF NOT EXISTS search_chunks_ai AFTER INSERT ON search_chunks BEGIN "
                    "INSERT INTO search_chunks_fts(rowid, chunk_text, section_title) "
                    "VALUES (new.rowid, new.chunk_text, new.section_title); END"
                ))
                await conn.execute(text(
                    "CREATE TRIGGER IF NOT EXISTS search_chunks_ad AFTER DELETE ON search_chunks BEGIN "
                    "INSERT INTO search_chunks_fts(search_chunks_fts, rowid, chunk_text, section_title) "
                    "VALUES ('delete', old.rowid, old.chunk_text, old.section_title); END"
                ))
                logger.info("FTS5 全文索引已启用")
            except Exception:
                logger.warning("FTS5 初始化失败（可能已存在）")

    asyncio.run(_init())


async def init_db_async() -> None:
    """异步初始化数据库。"""
    from sqlalchemy import text

    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with engine.connect() as conn:
        await conn.execute(text("PRAGMA journal_mode=WAL"))
        await conn.execute(text("PRAGMA foreign_keys=ON"))
    logger.info("所有数据库表已创建（异步）")


async def close_db() -> None:
    """关闭数据库连接。"""
    global _engine, _session_factory
    if _engine:
        await _engine.dispose()
        _engine = None
        _session_factory = None
        logger.info("数据库连接已关闭")
