"""Milvus 向量存储操作 - 每次操作创建新连接（兼容 pymilvus 3.0）"""

from pymilvus import MilvusClient, DataType
from pymilvus.milvus_client import IndexParams
from pymilvus import FieldSchema, CollectionSchema
from app.config import get_settings

COLLECTION_NAME = get_settings().MILVUS_COLLECTION_NAME

# 标记 Collection 是否已初始化（只建一次，不用缓存client）
_collection_ready = False


def _ensure_collection(settings=None):
    """首次调用时创建 Collection + 索引"""
    global _collection_ready
    if _collection_ready:
        return
    if settings is None:
        settings = get_settings()
    uri = f"http://{settings.MILVUS_HOST}:{settings.MILVUS_PORT}"
    client = MilvusClient(uri=uri)
    if not client.has_collection(COLLECTION_NAME):
        # pymilvus 3.0 需要显式定义 schema
        dim = settings.MILVUS_DIMENSION
        fields = [
            FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True,
                       max_length=128, auto_id=False),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=dim),
            FieldSchema(name="kb_id", dtype=DataType.VARCHAR, max_length=128),
            FieldSchema(name="doc_id", dtype=DataType.VARCHAR, max_length=128),
            FieldSchema(name="chunk_content", dtype=DataType.VARCHAR, max_length=4096),
            FieldSchema(name="metadata_", dtype=DataType.JSON),
        ]
        schema = CollectionSchema(fields, enable_dynamic_field=True)
        client.create_collection(
            collection_name=COLLECTION_NAME,
            schema=schema,
            metric_type="IP",
        )
        # 创建 HNSW 索引
        index_params = IndexParams()
        index_params.add_index(
            field_name="embedding",
            index_type="HNSW",
            metric_type="IP",
            params={"M": 16, "efConstruction": 200},
        )
        client.create_index(
            collection_name=COLLECTION_NAME,
            index_params=index_params,
        )
    client.load_collection(COLLECTION_NAME)
    client.close()
    _collection_ready = True


class VectorRepository:
    """每次操作独立创建连接，用完就关"""

    def _get_client(self) -> MilvusClient:
        settings = get_settings()
        uri = f"http://{settings.MILVUS_HOST}:{settings.MILVUS_PORT}"
        return MilvusClient(uri=uri)

    def __init__(self):
        _ensure_collection()

    def insert(self, chunk_id: str, kb_id: str, doc_id: str,
               chunk_content: str, embedding: list[float],
               metadata_: dict) -> str:
        client = self._get_client()
        try:
            client.insert(
                collection_name=COLLECTION_NAME,
                data=[{
                    "id": chunk_id,
                    "embedding": embedding,
                    "kb_id": kb_id,
                    "doc_id": doc_id,
                    "chunk_content": chunk_content[:4096],
                    "metadata_": metadata_,
                }],
            )
        finally:
            client.close()
        return chunk_id

    def search(self, query_vector: list[float], kb_id: str,
               top_k: int = 20) -> list[dict]:
        client = self._get_client()
        try:
            results = client.search(
                collection_name=COLLECTION_NAME,
                data=[query_vector],
                limit=top_k,
                filter=f'kb_id == "{kb_id}"',
                output_fields=["id", "doc_id", "chunk_content", "metadata_"],
            )
        finally:
            client.close()

        hits = []
        if results and len(results) > 0:
            inner = results[0] if isinstance(results[0], list) else results
            for hit in inner:
                entity = hit.get("entity", hit) if isinstance(hit, dict) else hit
                hits.append({
                    "chunk_id": str(entity.get("id", hit.get("id", ""))),
                    "doc_id": str(entity.get("doc_id", "")),
                    "content": str(entity.get("chunk_content", "")),
                    "score": float(hit.get("distance", 0)),
                    "metadata": entity.get("metadata_", {}),
                })
        return hits

    def delete_by_doc(self, doc_id: str) -> None:
        client = self._get_client()
        try:
            client.delete(
                collection_name=COLLECTION_NAME,
                filter=f'doc_id == "{doc_id}"',
            )
        finally:
            client.close()

    def delete_by_kb(self, kb_id: str) -> None:
        client = self._get_client()
        try:
            client.delete(
                collection_name=COLLECTION_NAME,
                filter=f'kb_id == "{kb_id}"',
            )
        finally:
            client.close()
