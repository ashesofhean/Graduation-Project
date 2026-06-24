"""Reranker 重排序 - BGE-Reranker 本地模型（使用 sentence-transformers）"""

import os
from functools import lru_cache
from sentence_transformers import CrossEncoder

LOCAL_RERANKER_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "..", "models", "BAAI", "bge-reranker-v2-m3"
)
LOCAL_RERANKER_PATH = os.path.abspath(LOCAL_RERANKER_PATH)


@lru_cache()
def get_reranker() -> CrossEncoder:
    if os.path.exists(LOCAL_RERANKER_PATH):
        print(f"[Reranker] 加载本地模型: {LOCAL_RERANKER_PATH}")
        return CrossEncoder(LOCAL_RERANKER_PATH)
    from app.config import get_settings
    settings = get_settings()
    print(f"[Reranker] 从 HuggingFace 加载: {settings.RERANKER_MODEL_NAME}")
    return CrossEncoder(settings.RERANKER_MODEL_NAME)


def rerank(query: str, candidates: list[dict], top_k: int = 5) -> list[dict]:
    """对候选文档进行重排序"""
    if not candidates:
        return []

    reranker = get_reranker()
    pairs = [[query, c["content"]] for c in candidates]
    scores = reranker.predict(pairs, show_progress_bar=False)

    for i, c in enumerate(candidates):
        c["rerank_score"] = float(scores[i])

    candidates.sort(key=lambda x: x.get("rerank_score", 0), reverse=True)
    return candidates[:top_k]
