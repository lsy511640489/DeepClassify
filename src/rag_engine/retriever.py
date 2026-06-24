"""混合检索引擎 — 语义搜索 (ChromaDB) + 关键词搜索 (SQLite FTS5) → RRF 融合。"""

from __future__ import annotations

from ..storage.database import get_session_factory
from ..utils.config import get_config
from ..utils.logging import get_logger
from .embedder import embed_text
from .vector_store import search_similar

logger = get_logger("retriever")


async def search(query: str, top_k: int | None = None) -> list[dict]:
    """混合检索主入口 — 嵌入不可用时降级为纯关键词搜索。

    Returns:
        [{project_id, project_name, chunk_text, score, section_title, source, matched_chunks}]
    """
    config = get_config()
    if top_k is None:
        top_k = config["rag"]["top_k"]

    # 1. 语义搜索（嵌入可能不可用）
    semantic_hits: list[dict] = []
    try:
        q_embedding = embed_text(query)
        semantic_hits = search_similar(q_embedding, top_k=top_k * 2)
    except Exception as e:
        logger.warning(f"语义搜索跳过，降级为纯关键词搜索: {e}")

    # 2. 关键词搜索 (SQLite FTS5)
    keyword_hits = await _keyword_search(query, top_k=top_k * 2)

    # 3. RRF 融合排序
    if semantic_hits:
        combined = _rrf_fusion(semantic_hits, keyword_hits)
    else:
        combined = sorted(keyword_hits, key=lambda h: h.get("score", 0), reverse=True)

    # 4. 按工程去重，聚合匹配片段
    return _aggregate_by_project(combined, top_k)


async def _keyword_search(query: str, top_k: int = 20) -> list[dict]:
    """关键词搜索：先 FTS5，失败或结果少时用 LIKE 兜底。"""
    factory = get_session_factory()
    async with factory() as session:
        from sqlalchemy import text

        hits = []
        # 1. 尝试 FTS5（英文有效）
        try:
            result = await session.execute(
                text(
                    "SELECT sc.id, sc.project_id, sc.chunk_text, sc.section_title, p.name "
                    "FROM search_chunks_fts fts "
                    "JOIN search_chunks sc ON sc.rowid = fts.rowid "
                    "JOIN projects p ON p.id = sc.project_id "
                    "WHERE search_chunks_fts MATCH :q "
                    "LIMIT :limit"
                ),
                {"q": _sanitize_fts5_query(query), "limit": top_k},
            )
            for row in result.fetchall():
                hits.append({
                    "id": row[0], "project_id": row[1], "document": row[2],
                    "metadata": {"section_title": row[3], "project_name": row[4]},
                    "score": 1.0, "source": "keyword",
                })
        except Exception:
            pass

        # 2. LIKE 兜底（中文等 FTS5 不支持的字符）
        if not hits:
            try:
                result = await session.execute(
                    text(
                        "SELECT sc.id, sc.project_id, sc.chunk_text, sc.section_title, p.name "
                        "FROM search_chunks sc "
                        "JOIN projects p ON p.id = sc.project_id "
                        "WHERE sc.chunk_text LIKE :q "
                        "LIMIT :limit"
                    ),
                    {"q": f"%{query}%", "limit": top_k},
                )
                for row in result.fetchall():
                    hits.append({
                        "id": row[0], "project_id": row[1], "document": row[2],
                        "metadata": {"section_title": row[3], "project_name": row[4]},
                        "score": 0.9, "source": "keyword_like",
                    })
            except Exception:
                pass

        return hits


def _sanitize_fts5_query(query: str) -> str:
    """清理 FTS5 查询字符串，保留中文和英文关键词。"""
    import re as _re
    # 移除 FTS5 特殊字符（保留所有语言的字词）
    safe = _re.sub(r'[*^$(){}[\]"~]', ' ', query)
    # 合并多余空格
    safe = _re.sub(r'\s+', ' ', safe).strip()
    if not safe:
        return query.replace("'", "''")
    # 用引号包裹整个查询做精确短语匹配
    words = safe.split()
    if len(words) == 1:
        return words[0]
    return '"' + safe + '"'


def _rrf_fusion(semantic: list[dict], keyword: list[dict], k: int = 60) -> list[dict]:
    """Reciprocal Rank Fusion — 融合两种搜索结果。

    RRF_score(doc) = Σ 1/(k + rank_i)
    """
    scores: dict[str, dict] = {}

    for rank, hit in enumerate(semantic):
        chunk_id = hit.get("id", f"sem_{rank}")
        rrf = 1.0 / (k + rank + 1)
        if chunk_id not in scores:
            scores[chunk_id] = {**hit, "rrf": rrf, "rank_semantic": rank}
        else:
            scores[chunk_id]["rrf"] = scores[chunk_id].get("rrf", 0) + rrf

    for rank, hit in enumerate(keyword):
        chunk_id = hit.get("id", f"kw_{rank}")
        rrf = 1.0 / (k + rank + 1)
        if chunk_id not in scores:
            scores[chunk_id] = {**hit, "rrf": rrf, "rank_keyword": rank}
        else:
            scores[chunk_id]["rrf"] = scores[chunk_id].get("rrf", 0) + rrf
            scores[chunk_id]["source"] = "hybrid"

    # 按 RRF 分数降序排列
    merged = sorted(scores.values(), key=lambda x: x["rrf"], reverse=True)
    # 归一化 score
    max_rrf = max((h["rrf"] for h in merged), default=0.01)
    for h in merged:
        h["score"] = round(h["rrf"] / max_rrf, 4)

    return merged


def _aggregate_by_project(hits: list[dict], top_k: int) -> list[dict]:
    """按 project_id 聚合匹配片段，返回去重结果。"""
    seen: dict[str, dict] = {}

    for hit in hits:
        pid = hit.get("metadata", {}).get("project_id", "") or hit.get("project_id", "")
        if not pid:
            continue

        if pid not in seen:
            seen[pid] = {
                "project_id": pid,
                "project_name": hit.get("metadata", {}).get("project_name", ""),
                "best_score": hit["score"],
                "matched_chunks": [],
                "source": hit.get("source", "semantic"),
            }

        seen[pid]["matched_chunks"].append({
            "text": hit.get("document", "")[:300],
            "section": hit.get("metadata", {}).get("section_title", ""),
            "score": hit["score"],
        })

    results = sorted(seen.values(), key=lambda x: x["best_score"], reverse=True)
    # 只保留前 3 个匹配片段
    for r in results:
        r["matched_chunks"] = sorted(
            r["matched_chunks"], key=lambda c: c["score"], reverse=True
        )[:3]

    return results[:top_k]
