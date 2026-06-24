"""文档数据访问"""

from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.document import Document
from app.models.chunk import Chunk


class DocumentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, doc_id: str) -> Document | None:
        return await self.db.get(Document, doc_id)

    async def list_by_kb(self, kb_id: str, page: int = 1, page_size: int = 20):
        offset = (page - 1) * page_size
        q = (
            select(Document)
            .where(Document.kb_id == kb_id)
            .order_by(Document.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        items = (await self.db.execute(q)).scalars().all()

        count_q = select(func.count()).select_from(Document).where(Document.kb_id == kb_id)
        total = (await self.db.execute(count_q)).scalar() or 0

        return list(items), total

    async def create(self, doc: Document) -> Document:
        self.db.add(doc)
        await self.db.flush()
        await self.db.refresh(doc)
        return doc

    async def update(self, doc: Document) -> Document:
        await self.db.flush()
        await self.db.refresh(doc)
        return doc

    async def delete(self, doc_id: str) -> None:
        doc = await self.get_by_id(doc_id)
        if doc:
            await self.db.delete(doc)
            await self.db.flush()

    async def bulk_insert_chunks(self, chunks: list[Chunk]) -> None:
        self.db.add_all(chunks)
        await self.db.flush()
