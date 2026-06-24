"""文档管理服务"""

from sqlalchemy.ext.asyncio import AsyncSession
from app.models.document import Document
from app.repositories.doc_repo import DocumentRepository
from app.repositories.kb_repo import KBRepository
from app.repositories.file_repo import FileRepository
from app.repositories.vector_repo import VectorRepository
from app.utils.exceptions import NotFoundError, ForbiddenError, ValidationError

ALLOWED_TYPES = {"pdf", "docx", "md", "txt"}


class DocumentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.doc_repo = DocumentRepository(db)
        self.kb_repo = KBRepository(db)

    async def upload(self, kb_id: str, user_id: str, filename: str,
                     file_size: int, content_type: str) -> Document:
        # 校验知识库存在且有权限
        kb = await self.kb_repo.get_by_id(kb_id)
        if not kb:
            raise NotFoundError("知识库不存在")
        if kb.owner_id != user_id:
            raise ForbiddenError("无权向该知识库上传文档")

        # 校验文件类型
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in ALLOWED_TYPES:
            raise ValidationError(f"不支持的文件类型: {ext}，支持: {', '.join(ALLOWED_TYPES)}")

        # 检查文件大小
        from app.config import get_settings
        max_bytes = get_settings().MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if file_size > max_bytes:
            raise ValidationError(f"文件过大，最大支持 {get_settings().MAX_UPLOAD_SIZE_MB}MB")

        # 创建文档记录
        doc = Document(
            kb_id=kb_id,
            filename=filename,
            file_type=ext,
            file_size=file_size,
            minio_path=f"{kb_id}/{filename}",
            status="pending",
        )
        return await self.doc_repo.create(doc)

    async def get(self, doc_id: str, user_id: str) -> Document:
        doc = await self.doc_repo.get_by_id(doc_id)
        if not doc:
            raise NotFoundError("文档不存在")

        kb = await self.kb_repo.get_by_id(doc.kb_id)
        if not kb or kb.owner_id != user_id:
            raise ForbiddenError("无权访问该文档")
        return doc

    async def list_by_kb(self, kb_id: str, user_id: str, page: int = 1, page_size: int = 20):
        kb = await self.kb_repo.get_by_id(kb_id)
        if not kb:
            raise NotFoundError("知识库不存在")
        if kb.owner_id != user_id:
            raise ForbiddenError("无权访问该知识库")

        docs, total = await self.doc_repo.list_by_kb(kb_id, page, page_size)
        return [{
            "id": d.id, "kb_id": d.kb_id, "filename": d.filename,
            "file_type": d.file_type, "file_size": d.file_size,
            "status": d.status, "chunk_count": d.chunk_count,
            "error_message": d.error_message, "created_at": d.created_at,
        } for d in docs], total

    async def update_status(self, doc_id: str, status: str, chunk_count: int = 0,
                            error_message: str = "") -> Document:
        doc = await self.doc_repo.get_by_id(doc_id)
        if doc:
            doc.status = status
            doc.chunk_count = chunk_count
            doc.error_message = error_message
            return await self.doc_repo.update(doc)
        return None

    async def delete(self, doc_id: str, user_id: str) -> None:
        doc = await self.get(doc_id, user_id)
        if not doc:
            return

        # 1. 删 MinIO 文件
        file_repo = FileRepository()
        file_repo.delete(doc.minio_path)

        # 2. 删 Milvus 向量
        vector_repo = VectorRepository()
        vector_repo.delete_by_doc(doc_id)

        # 3. 删 PG 记录（级联删 chunks）
        await self.doc_repo.delete(doc_id)
