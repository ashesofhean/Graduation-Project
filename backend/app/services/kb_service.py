"""知识库服务"""

from sqlalchemy.ext.asyncio import AsyncSession
from app.models.knowledge_base import KnowledgeBase
from app.repositories.kb_repo import KBRepository
from app.utils.exceptions import NotFoundError, ForbiddenError


class KBService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = KBRepository(db)

    async def create(self, user_id: str, name: str, description: str = "",
                     chunk_size: int = 500, chunk_overlap: int = 50) -> KnowledgeBase:
        kb = KnowledgeBase(
            name=name,
            description=description,
            owner_id=user_id,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        return await self.repo.create(kb)

    async def get(self, kb_id: str, user_id: str) -> dict:
        kb = await self.repo.get_by_id(kb_id)
        if not kb:
            raise NotFoundError("知识库不存在")
        if kb.owner_id != user_id:
            raise ForbiddenError("无权访问该知识库")

        doc_count = await self.repo.count_documents(kb_id)
        return {
            "id": kb.id,
            "name": kb.name,
            "description": kb.description,
            "owner_id": kb.owner_id,
            "chunk_size": kb.chunk_size,
            "chunk_overlap": kb.chunk_overlap,
            "document_count": doc_count,
            "created_at": kb.created_at,
            "updated_at": kb.updated_at,
        }

    async def list_by_user(self, user_id: str, page: int = 1, page_size: int = 20):
        items, total = await self.repo.list_by_owner(user_id, page, page_size)
        result = []
        for kb in items:
            doc_count = await self.repo.count_documents(kb.id)
            result.append({
                "id": kb.id,
                "name": kb.name,
                "description": kb.description,
                "owner_id": kb.owner_id,
                "chunk_size": kb.chunk_size,
                "chunk_overlap": kb.chunk_overlap,
                "document_count": doc_count,
                "created_at": kb.created_at,
                "updated_at": kb.updated_at,
            })
        return result, total

    async def update(self, kb_id: str, user_id: str, **kwargs) -> KnowledgeBase:
        kb = await self.repo.get_by_id(kb_id)
        if not kb:
            raise NotFoundError("知识库不存在")
        if kb.owner_id != user_id:
            raise ForbiddenError("无权修改该知识库")

        for key, value in kwargs.items():
            if value is not None and hasattr(kb, key):
                setattr(kb, key, value)
        return await self.repo.update(kb)

    async def delete(self, kb_id: str, user_id: str) -> None:
        kb = await self.repo.get_by_id(kb_id)
        if not kb:
            raise NotFoundError("知识库不存在")
        if kb.owner_id != user_id:
            raise ForbiddenError("无权删除该知识库")

        # 1. 清理 Milvus 向量
        from app.repositories.vector_repo import VectorRepository
        vector_repo = VectorRepository()
        vector_repo.delete_by_kb(kb_id)

        # 2. 级联删除 PG 记录（SQLAlchemy cascade 处理文档/chunk）
        await self.repo.delete(kb_id)
