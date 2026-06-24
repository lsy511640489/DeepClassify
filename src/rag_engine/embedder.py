"""嵌入服务 — sentence-transformers 封装，离线优先。"""

from __future__ import annotations

import asyncio
import os as _os
from concurrent.futures import ThreadPoolExecutor

from ..utils.config import get_config
from ..utils.logging import get_logger

logger = get_logger("embedder")

_model = None
_model_name: str | None = None
_ready: bool = False
_error: str | None = None
_executor = ThreadPoolExecutor(max_workers=2)


def is_ready() -> bool:
    return _ready


def get_error() -> str | None:
    return _error


def _load_model_sync() -> None:
    global _model, _model_name, _ready, _error
    config = get_config()
    name = config["rag"]["embedding_model"]
    if _model is not None and _model_name == name:
        _ready = True
        return

    cache_dir = _os.path.join(_os.path.dirname(config["storage"]["vectordb_path"]), "model_cache")

    # 检测本地缓存 → 离线加载，不联网
    local_only = False
    model_dir = _os.path.join(cache_dir, "models--sentence-transformers--all-MiniLM-L6-v2")
    if _os.path.isdir(model_dir):
        local_only = True
        logger.info("检测到本地模型缓存，离线加载中...")

    logger.info(f"加载嵌入模型: {name} (local_only={local_only}) ...")

    # 超时时间: 有缓存 30s，无缓存首次下载 120s
    load_timeout = 30 if local_only else 120
    max_retries = 2
    last_error = None

    import concurrent.futures

    for attempt in range(max_retries):
        pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)

        def _do_load():
            from sentence_transformers import SentenceTransformer
            return SentenceTransformer(name, trust_remote_code=True,
                                        cache_folder=cache_dir, local_files_only=local_only)

        future = pool.submit(_do_load)
        try:
            _model = future.result(timeout=load_timeout)
            _model_name = name
            _ready = True
            _error = None
            try:
                dim = _model.get_embedding_dimension()
            except AttributeError:
                dim = _model.get_sentence_embedding_dimension()
            logger.info(f"嵌入模型已就绪 (维度: {dim})")
            pool.shutdown(wait=False)
            return
        except concurrent.futures.TimeoutError:
            last_error = f"模型加载超时 ({load_timeout}s)"
            future.cancel()
        except Exception as e:
            last_error = str(e)[:200]
        finally:
            pool.shutdown(wait=False)

        if attempt < max_retries - 1:
            logger.warning(f"模型加载失败 (尝试 {attempt + 1}/{max_retries}): {last_error}，重试中...")
            import time
            time.sleep(2)

    _error = last_error or "未知错误"
    _ready = False
    logger.warning(
        f"嵌入模型不可用，语义搜索将被禁用。"
        f"原因: {_error}。"
        f"解决方案: 1) 确保网络连接正常（首次需下载模型 ~120MB）; "
        f"2) 或将模型手动放入 {cache_dir}"
    )


def embed_text(text: str) -> list[float]:
    _load_model_sync()
    if not _ready:
        raise RuntimeError(
            f"语义搜索不可用：嵌入模型未就绪 ({_error or '未知错误'})。"
            f"将降级为关键词搜索。"
        )
    vec = _model.encode(text, normalize_embeddings=True)
    return vec.tolist()


def embed_batch(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    _load_model_sync()
    if not _ready:
        raise RuntimeError(
            f"索引嵌入不可用：嵌入模型未就绪 ({_error or '未知错误'})。"
            f"将仅建立关键词索引。"
        )
    vecs = _model.encode(texts, normalize_embeddings=True, batch_size=batch_size, show_progress_bar=False)
    return vecs.tolist()


async def embed_batch_async(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_executor, lambda: embed_batch(texts, batch_size))
