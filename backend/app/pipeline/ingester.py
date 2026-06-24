"""文档处理流水线总装 - 解析→清洗→分块→向量化→入库"""

import re
from typing import TypedDict
from app.repositories.file_repo import FileRepository
from app.repositories.vector_repo import VectorRepository
from app.core.embedding import embed_texts
from app.pipeline.parser import parse_document
from app.pipeline.cleaner import clean_text
from app.pipeline.splitter import split_text


class ChunkData(TypedDict):
    chunk_id: str
    content: str
    chunk_index: int
    page_number: int
    total_chunks: int
    metadata_: dict


def extract_page_numbers(text: str) -> list[int]:
    """从文本中提取每块的原始页码范围（基于 [页码 N] 标记）"""
    pages = re.findall(r'\[页码 (\d+)\]', text)
    return [int(p) for p in pages]


def run_ingestion_pipeline(
    minio_path: str,
    file_type: str,
    kb_id: str,
    doc_id: str,
    doc_name: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
    strategy: str = "recursive",
) -> tuple[int, list[ChunkData]]:
    """
    完整文档处理流水线：
    1. 从 MinIO 下载文件
    2. 解析文档提取文本
    3. 清洗文本
    4. 分块
    5. 批量向量化
    6. 写入 Milvus
    7. 返回 chunk 信息供调用方写入 PostgreSQL

    返回: (chunk 数量, chunk 数据列表)
    """
    # 1. 下载文件到临时路径
    file_repo = FileRepository()
    import tempfile, os as _os
    tmp_path = _os.path.join(tempfile.gettempdir(), f"rag_ingest_{doc_id}.{file_type}")
    file_repo.download(minio_path, tmp_path)
    with open(tmp_path, "rb") as f:
        file_bytes = f.read()
    # 清理临时文件
    try:
        _os.remove(tmp_path)
    except Exception:
        pass

    # 2. 解析
    raw_text = parse_document(file_bytes, file_type)

    # 3. 清洗
    cleaned_text = clean_text(raw_text)

    # 4. 分块
    chunks_text = split_text(cleaned_text, strategy=strategy,
                             chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    if not chunks_text:
        return 0, []

    # 5. 批量向量化
    embeddings = embed_texts(chunks_text)

    # 6. 提取每块的页码（基于原始文本中的 [页码 N] 标记）
    page_numbers = extract_page_numbers(raw_text)

    # 7. 写入 Milvus + 收集 chunk 数据
    vector_repo = VectorRepository()
    chunks_data: list[ChunkData] = []
    for i, (chunk_txt, emb) in enumerate(zip(chunks_text, embeddings)):
        chunk_id = f"{doc_id[:25]}_{i:06d}"  # 确保 id 不超过 32 字符
        page_num = page_numbers[i] if i < len(page_numbers) else 0
        meta = {
            "doc_name": doc_name,
            "doc_id": doc_id,
            "page_number": page_num,
            "chunk_index": i,
            "total_chunks": len(chunks_text),
            "file_type": file_type,
        }

        vector_repo.insert(
            chunk_id=chunk_id,
            kb_id=kb_id,
            doc_id=doc_id,
            chunk_content=chunk_txt,
            embedding=emb,
            metadata_=meta,
        )
        chunks_data.append(ChunkData(
            chunk_id=chunk_id,
            content=chunk_txt,
            chunk_index=i,
            page_number=page_num,
            total_chunks=len(chunks_text),
            metadata_=meta,
        ))

    return len(chunks_text), chunks_data
