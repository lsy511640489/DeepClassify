"""索引管理 — 文档 → 分块 → 嵌入 → ChromaDB + SQLite。"""

from __future__ import annotations

import uuid

from ..storage.database import get_session_factory
from ..storage.repository import (
    delete_search_chunks,
    get_document,
    get_project,
    get_search_chunks,
    save_search_chunks,
)
from ..utils.logging import get_logger
from .chunker import chunk_document
from .embedder import embed_batch
from .vector_store import add_chunks, delete_by_project

logger = get_logger("indexer")


async def index_project(project_id: str) -> int:
    """为单个工程建立全文+向量索引。

    Returns:
        索引的 chunk 数量
    """
    factory = get_session_factory()
    async with factory() as session:
        # 获取文档
        doc = await get_document(session, project_id)
        if not doc:
            logger.warning(f"工程 {project_id} 无文档，跳过索引")
            return 0

        # 1. 分块
        chunks = chunk_document(doc.content)
        if not chunks:
            logger.warning(f"工程 {project_id} 文档为空，跳过索引")
            return 0

        logger.info(f"工程 {project_id} 分为 {len(chunks)} 个 chunk")

        # 2. 批量嵌入（可能失败，不影响 SQLite 关键词索引）
        texts = [c["text"] for c in chunks]
        chunk_ids = [f"{project_id}_{i}" for i in range(len(chunks))]

        from .embedder import is_ready, embed_batch, embed_batch_async
        embeddings = None
        try:
            # 异步加载模型（不阻塞事件循环）
            import asyncio
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, lambda: None)  # 确保 executor 可用
            embeddings = await embed_batch_async(texts)
        except Exception as e:
            logger.warning(f"嵌入失败（将仅使用关键词搜索）: {e}")

        # 3. 存入 ChromaDB（仅当嵌入成功）
        if embeddings:
            metadatas = [
                {
                    "project_id": project_id,
                    "section_title": c.get("section_title", ""),
                    "chunk_index": i,
                }
                for i, c in enumerate(chunks)
            ]
            add_chunks(
                ids=chunk_ids,
                embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )

        # 4. 存入 SQLite（用于 FTS5 + 元数据查询）
        chunk_records = [
            {
                "id": str(uuid.uuid4()),
                "project_id": project_id,
                "chroma_id": chunk_ids[i],
                "chunk_text": texts[i],
                "section_title": c.get("section_title", ""),
                "token_count": len(texts[i]),
            }
            for i, c in enumerate(chunks)
        ]
        await save_search_chunks(session, chunk_records)

        logger.info(f"工程 {project_id} 索引完成: {len(chunks)} chunks")
        return len(chunks)


async def deindex_project(project_id: str) -> None:
    """删除工程的索引（向量 + SQLite 记录）。"""
    delete_by_project(project_id)
    factory = get_session_factory()
    async with factory() as session:
        await delete_search_chunks(session, project_id)
    logger.info(f"工程 {project_id} 索引已清除")


async def reindex_all() -> dict:
    """重建全部工程索引。

    Returns:
        {total, indexed, errors}
    """
    factory = get_session_factory()
    async with factory() as session:
        from ..storage.repository import list_projects
        projects = await list_projects(session, status="ready", limit=10000)

    total = len(projects)
    indexed = 0
    errors = 0

    for p in projects:
        try:
            await deindex_project(p.id)
            await index_project(p.id)
            indexed += 1
        except Exception:
            logger.exception(f"重建索引失败: {p.name}")
            errors += 1

    logger.info(f"全量重建索引完成: {indexed}/{total} (errors={errors})")
    return {"total": total, "indexed": indexed, "errors": errors}
