"""Celery 异步文档处理任务"""

from app.tasks.celery_app import celery_app
from app.pipeline.ingester import run_ingestion_pipeline
from loguru import logger


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_document(self, doc_id: str):
    """
    异步处理文档：
    1. 查 PG 获取文档信息
    2. 跑解析流水线
    3. 更新文档状态
    """
    import asyncio
    from app.database import AsyncSessionLocal
    from app.repositories.doc_repo import DocumentRepository
    from app.repositories.kb_repo import KBRepository

    async def _process():
        async with AsyncSessionLocal() as db:
            doc_repo = DocumentRepository(db)
            kb_repo = KBRepository(db)

            doc = await doc_repo.get_by_id(doc_id)
            if not doc:
                logger.error(f"文档不存在: {doc_id}")
                return

            kb = await kb_repo.get_by_id(doc.kb_id)
            if not kb:
                logger.error(f"知识库不存在: {doc.kb_id}")
                return

            try:
                # 更新状态为处理中
                doc.status = "parsing"
                await doc_repo.update(doc)
                await db.commit()

                # 跑流水线
                chunk_count = run_ingestion_pipeline(
                    minio_path=doc.minio_path,
                    file_type=doc.file_type,
                    kb_id=doc.kb_id,
                    doc_id=doc.id,
                    doc_name=doc.filename,
                    chunk_size=kb.chunk_size,
                    chunk_overlap=kb.chunk_overlap,
                    strategy="recursive",
                )

                # 更新为完成
                doc.status = "done"
                doc.chunk_count = chunk_count
                await doc_repo.update(doc)
                await db.commit()

                logger.info(f"文档处理完成: {doc.filename}, 生成 {chunk_count} 个块")

            except Exception as e:
                logger.error(f"文档处理失败: {doc.filename}, 错误: {e}")
                doc.status = "failed"
                doc.error_message = str(e)
                await doc_repo.update(doc)
                await db.commit()

                # 重试
                raise self.retry(exc=e)

    asyncio.run(_process())
