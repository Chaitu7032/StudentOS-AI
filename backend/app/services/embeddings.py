import asyncio
from functools import lru_cache

from app.config import get_settings

settings = get_settings()
_model = None
_model_lock = asyncio.Lock()
_reranker = None
_reranker_lock = asyncio.Lock()

# Recommended query instruction prefix for BGE English v1.5 retrieval models.
_BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=1)
def _load_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.embedding_model)


@lru_cache(maxsize=1)
def _load_reranker():
    from sentence_transformers import CrossEncoder

    return CrossEncoder(settings.reranker_model)


async def get_embedding_model():
    global _model
    if _model is not None:
        return _model
    async with _model_lock:
        if _model is None:
            loop = asyncio.get_running_loop()
            _model = await loop.run_in_executor(None, _load_model)
    return _model


async def get_reranker_model():
    global _reranker
    if _reranker is not None:
        return _reranker
    async with _reranker_lock:
        if _reranker is None:
            loop = asyncio.get_running_loop()
            _reranker = await loop.run_in_executor(None, _load_reranker)
    return _reranker


def _format_query(query: str) -> str:
    model_name = settings.embedding_model.lower()
    if "bge-" in model_name and "en" in model_name:
        return f"{_BGE_QUERY_PREFIX}{query}"
    return query


async def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    model = await get_embedding_model()
    loop = asyncio.get_running_loop()

    def _encode():
        vectors = model.encode(texts, normalize_embeddings=True)
        return [v.tolist() for v in vectors]

    return await loop.run_in_executor(None, _encode)


async def embed_query(query: str) -> list[float]:
    results = await embed_texts([_format_query(query)])
    return results[0]


async def rerank_texts(query: str, texts: list[str]) -> list[float]:
    """Score (query, document) pairs using the configured local cross-encoder."""
    if not texts:
        return []
    reranker = await get_reranker_model()
    loop = asyncio.get_running_loop()

    def _predict():
        pairs = [[query, text] for text in texts]
        scores = reranker.predict(pairs)
        return [float(s) for s in scores]

    return await loop.run_in_executor(None, _predict)
