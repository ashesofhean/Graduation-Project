"""文本向量化引擎 - BGE-M3 本地模型"""

import os
from functools import lru_cache
from sentence_transformers import SentenceTransformer

# 本地模型路径（优先使用）
LOCAL_MODEL_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "..", "models", "BAAI", "bge-m3"
)
LOCAL_MODEL_PATH = os.path.abspath(LOCAL_MODEL_PATH)


@lru_cache()
def get_embedding_model() -> SentenceTransformer:
    """延迟加载模型（全局单例）"""
    # 优先本地路径
    if os.path.exists(LOCAL_MODEL_PATH):
        print(f"[Embedding] 加载本地模型: {LOCAL_MODEL_PATH}")
        return SentenceTransformer(LOCAL_MODEL_PATH)
    # 兜底：从 HuggingFace 下载
    from app.config import get_settings
    settings = get_settings()
    print(f"[Embedding] 从 HuggingFace 加载: {settings.EMBEDDING_MODEL_NAME}")
    return SentenceTransformer(settings.EMBEDDING_MODEL_NAME)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """批量文本向量化"""
    model = get_embedding_model()
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return embeddings.tolist()


def embed_query(query: str) -> list[float]:
    """单条查询向量化"""
    return embed_texts([query])[0]
