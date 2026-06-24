"""知识库数据访问"""

from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
from sqlalchemy.orm import selectinload
from app.models.knowledge_base import KnowledgeBase
from app.models.document import Document


class KBRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, kb_id: str) -> KnowledgeBase | None:
        result = await self.db.execute(
            select(KnowledgeBase).where(KnowledgeBase.id == kb_id)
        )
        return result.scalar_one_or_none()

    async def list_by_owner(self, owner_id: str, page: int = 1, page_size: int = 20):
        offset = (page - 1) * page_size

        # 查总数
        count_q = select(func.count()).select_from(KnowledgeBase).where(
            KnowledgeBase.owner_id == owner_id
        )
        total = (await self.db.execute(count_q)).scalar()

        # 查列表
        q = (
            select(KnowledgeBase)
            .where(KnowledgeBase.owner_id == owner_id)
            .order_by(KnowledgeBase.updated_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        items = (await self.db.execute(q)).scalars().all()
        return list(items), total

    async def create(self, kb: KnowledgeBase) -> KnowledgeBase:
        self.db.add(kb)
        await self.db.flush()
        await self.db.refresh(kb)
        return kb

    async def update(self, kb: KnowledgeBase) -> KnowledgeBase:
        await self.db.flush()
        await self.db.refresh(kb)
        return kb

    async def delete(self, kb_id: str) -> None:
        kb = await self.get_by_id(kb_id)
        if kb:
            await self.db.delete(kb)
            await self.db.flush()

    async def count_documents(self, kb_id: str) -> int:
        q = select(func.count()).select_from(Document).where(Document.kb_id == kb_id)
        return (await self.db.execute(q)).scalar() or 0
