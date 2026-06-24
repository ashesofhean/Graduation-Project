"""对话 & 消息数据访问"""

from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.models.conversation import Conversation
from app.models.message import Message


class ConversationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, conv_id: str) -> Conversation | None:
        result = await self.db.execute(
            select(Conversation).where(Conversation.id == conv_id)
        )
        return result.scalar_one_or_none()

    async def list_by_user(self, user_id: str, page: int = 1, page_size: int = 20):
        offset = (page - 1) * page_size
        count_q = (
            select(func.count())
            .select_from(Conversation)
            .where(Conversation.user_id == user_id)
        )
        total = (await self.db.execute(count_q)).scalar() or 0

        q = (
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        items = (await self.db.execute(q)).scalars().all()
        return list(items), total

    async def create(self, conv: Conversation) -> Conversation:
        self.db.add(conv)
        await self.db.flush()
        await self.db.refresh(conv)
        return conv

    async def update(self, conv: Conversation) -> Conversation:
        await self.db.flush()
        await self.db.refresh(conv)
        return conv

    async def delete(self, conv_id: str) -> None:
        conv = await self.get_by_id(conv_id)
        if conv:
            await self.db.delete(conv)
            await self.db.flush()

    async def save_message(self, message: Message) -> Message:
        self.db.add(message)
        await self.db.flush()
        await self.db.refresh(message)
        return message

    async def get_messages(self, conv_id: str) -> list[Message]:
        q = (
            select(Message)
            .where(Message.conv_id == conv_id)
            .order_by(Message.created_at.asc())
        )
        return list((await self.db.execute(q)).scalars().all())

    async def get_last_messages(self, conv_id: str, limit: int = 10) -> list[Message]:
        """获取最近N条消息，用于拼对话上下文"""
        q = (
            select(Message)
            .where(Message.conv_id == conv_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = (await self.db.execute(q)).scalars().all()
        return list(reversed(messages))
