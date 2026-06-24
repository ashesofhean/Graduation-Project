"""文档路由 - 上传 / 删除 / 列表"""

from fastapi import APIRouter, Depends, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.services.doc_service import DocumentService
from app.repositories.file_repo import FileRepository
from app.repositories.doc_repo import DocumentRepository
from app.pipeline.ingester import run_ingestion_pipeline
from app.utils.exceptions import ValidationError

router = APIRouter(prefix="/knowledge-bases", tags=["文档"])


@router.post("/{kb_id}/documents")
async def upload_document(
    kb_id: str,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """上传文档并处理"""
    if not file.filename:
        raise ValidationError("文件名不能为空")

    # 读取文件内容
    content = await file.read()
    file_size = len(content)

    # 创建文档记录
    service = DocumentService(db)
    doc = await service.upload(kb_id, user.id, file.filename, file_size, file.content_type or "")

    # 保存到 MinIO
    file_repo = FileRepository()
    object_name = f"{kb_id}/{doc.id}/{file.filename}"
    file_repo.upload_bytes(object_name, content, file.content_type or "application/octet-stream")
    doc.minio_path = object_name
    doc_repo = DocumentRepository(db)
    await doc_repo.update(doc)

    # 同步处理文档（直接在当前线程，小文档很快）
    doc.status = "parsing"
    await doc_repo.update(doc)
    await db.commit()

    chunk_count = 0
    error_msg = ""
    try:
        chunk_count, chunks_data = run_ingestion_pipeline(
            minio_path=object_name,
            file_type=doc.file_type,
            kb_id=kb_id,
            doc_id=doc.id,
            doc_name=file.filename,
        )
        # 将 chunks 写入 PostgreSQL（供 BM25 及后续检索使用）
        if chunks_data:
            from app.models.chunk import Chunk
            pg_chunks = [
                Chunk(
                    id=cd["chunk_id"],
                    doc_id=doc.id,
                    kb_id=kb_id,
                    content=cd["content"],
                    chunk_index=cd["chunk_index"],
                    page_number=cd["page_number"],
                    vector_id=cd["chunk_id"],
                    metadata_=cd["metadata_"],
                )
                for cd in chunks_data
            ]
            await doc_repo.bulk_insert_chunks(pg_chunks)
        doc.status = "done"
        doc.chunk_count = chunk_count
    except Exception as e:
        doc.status = "failed"
        doc.error_message = str(e)[:500]
        error_msg = str(e)

    await doc_repo.update(doc)
    await db.commit()

    return {
        "document_id": doc.id,
        "filename": file.filename,
        "status": doc.status,
        "chunk_count": chunk_count,
        "error": error_msg if error_msg else None,
    }


@router.get("/{kb_id}/documents")
async def list_documents(
    kb_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = DocumentService(db)
    items, total = await service.list_by_kb(kb_id, user.id, page, page_size)
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.delete("/{kb_id}/documents/{doc_id}")
async def delete_document(
    kb_id: str,
    doc_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = DocumentService(db)
    await service.delete(doc_id, user.id)
    return {"detail": "ok"}
