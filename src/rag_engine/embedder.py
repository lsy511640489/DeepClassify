"""嵌入服务 — sentence-transformers 封装，优雅降级。"""

from __future__ import annotations

import asyncio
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
    if _error:
        return  # 已尝试过且失败，不再重试

    logger.info(f"加载嵌入模型: {name} ...")

    def _do_load():
        import os
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(
            name, trust_remote_code=True,
            cache_folder=os.path.join(
                os.path.dirname(config["storage"]["vectordb_path"]),
                "model_cache",
            ),
        )

    import concurrent.futures
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = pool.submit(_do_load)
    try:
        _model = future.result(timeout=8)
        _model_name = name
        _ready = True
        _error = None
        dim = _model.get_sentence_embedding_dimension()
        logger.info(f"嵌入模型已就绪 (维度: {dim})")
    except concurrent.futures.TimeoutError:
        _error = "模型下载超时（网络不通或 huggingface 不可达）"
        _ready = False
        future.cancel()
        logger.warning(f"嵌入模型不可用: {_error}")
    except Exception as e:
        _error = str(e)[:200]
        _ready = False
        logger.warning(f"嵌入模型不可用: {_error}")
    pool.shutdown(wait=False)  # 不等待卡住的线程


def embed_text(text: str) -> list[float]:
    """同步嵌入（在后台线程中运行，不阻塞调用者）。"""
    _load_model_sync()
    if not _ready:
        raise RuntimeError(_error or "嵌入模型未就绪")
    vec = _model.encode(text, normalize_embeddings=True)
    return vec.tolist()


def embed_batch(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    """批量嵌入。"""
    _load_model_sync()
    if not _ready:
        raise RuntimeError(_error or "嵌入模型未就绪")
    vecs = _model.encode(
        texts, normalize_embeddings=True,
        batch_size=batch_size, show_progress_bar=False,
    )
    return vecs.tolist()


async def embed_batch_async(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    """异步批量嵌入（不阻塞事件循环）。"""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        _executor, lambda: embed_batch(texts, batch_size)
    )
