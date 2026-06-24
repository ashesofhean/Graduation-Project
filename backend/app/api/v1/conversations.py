"""对话路由 - CRUD"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.chat import ConversationCreate
from app.services.chat_service import ChatService

router = APIRouter(prefix="/conversations", tags=["对话"])


@router.post("")
async def create_conversation(
    req: ConversationCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = ChatService(db)
    conv = await service.get_or_create_conversation(user.id, req.kb_id, req.title)
    return {
        "id": conv.id,
        "user_id": conv.user_id,
        "kb_id": conv.kb_id,
        "title": conv.title,
        "created_at": conv.created_at.isoformat() if conv.created_at else None,
        "updated_at": conv.updated_at.isoformat() if conv.updated_at else None,
    }


@router.get("")
async def list_conversations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = ChatService(db)
    items, total = await service.list_conversations(user.id, page, page_size)
    result = [{
        "id": c.id, "user_id": c.user_id, "kb_id": c.kb_id,
        "title": c.title,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
    } for c in items]
    return {"items": result, "total": total, "page": page, "page_size": page_size}


@router.delete("/{conv_id}")
async def delete_conversation(
    conv_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = ChatService(db)
    await service.delete_conversation(conv_id, user.id)
    return {"detail": "ok"}


@router.get("/{conv_id}/messages")
async def get_messages(
    conv_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = ChatService(db)
    return await service.get_messages(conv_id, user.id)
