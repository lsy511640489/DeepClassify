"""向量存储 — ChromaDB 封装，持久化 + 语义搜索。"""

from __future__ import annotations

import chromadb
from chromadb.config import Settings as ChromaSettings

from ..utils.config import get_config
from ..utils.logging import get_logger

logger = get_logger("vector_store")

_client: chromadb.ClientAPI | None = None
_collection: chromadb.Collection | None = None

COLLECTION_NAME = "deepclassify_projects"


def _get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        config = get_config()
        path = config["storage"]["vectordb_path"]
        _client = chromadb.PersistentClient(
            path=path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        logger.info(f"ChromaDB 已连接: {path}")
    return _client


def get_collection() -> chromadb.Collection:
    """获取（或创建）项目文档 collection。"""
    global _collection
    if _collection is None:
        client = _get_client()
        try:
            _collection = client.get_collection(COLLECTION_NAME)
        except Exception:
            _collection = client.create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
        logger.info(f"ChromaDB collection: {COLLECTION_NAME} (count={_collection.count()})")
    return _collection


def add_chunks(
    ids: list[str],
    embeddings: list[list[float]],
    documents: list[str],
    metadatas: list[dict],
) -> None:
    """批量添加文档块到向量库。"""
    coll = get_collection()
    coll.add(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)
    logger.debug(f"已索引 {len(ids)} 个 chunks")


def search_similar(
    query_embedding: list[float],
    top_k: int = 10,
    filter_project_id: str | None = None,
) -> list[dict]:
    """语义搜索 — 返回最相似的文档块。

    Returns:
        [{id, document, metadata, distance, score}]
    """
    coll = get_collection()
    where = None
    if filter_project_id:
        where = {"project_id": filter_project_id}

    results = coll.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    # 转换 ChromaDB 返回格式
    hits: list[dict] = []
    if results["ids"] and results["ids"][0]:
        for i, chunk_id in enumerate(results["ids"][0]):
            distance = results["distances"][0][i] if results["distances"] else 0
            # cosine distance → similarity score
            score = 1.0 - (distance / 2.0)  # cosine distance ∈ [0,2]
            hits.append({
                "id": chunk_id,
                "document": results["documents"][0][i] if results["documents"] else "",
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                "score": round(max(0, min(1, score)), 4),
                "source": "semantic",
            })

    return hits


def clear_all() -> int:
    """清空全部向量。"""
    coll = get_collection()
    try:
        count = coll.count()
        if count > 0:
            all_ids = coll.get()["ids"]
            if all_ids:
                coll.delete(ids=all_ids)
        logger.info(f"已清空全部向量 (共 {count} 条)")
        return count
    except Exception:
        logger.exception("清空向量失败")
        return -1


def delete_by_project(project_id: str) -> int:
    """删除指定工程的全部向量。"""
    coll = get_collection()
    try:
        results = coll.get(where={"project_id": project_id})
        if results["ids"]:
            coll.delete(ids=results["ids"])
            logger.debug(f"已删除 {len(results['ids'])} 个向量 (project={project_id})")
            return len(results["ids"])
    except Exception:
        logger.exception("删除向量失败")
    return 0


def get_count() -> int:
    return get_collection().count()
