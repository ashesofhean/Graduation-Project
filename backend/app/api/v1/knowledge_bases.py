"""知识库路由 - CRUD"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.kb import KBCreateRequest, KBUpdateRequest, KBResponse
from app.services.kb_service import KBService

router = APIRouter(prefix="/knowledge-bases", tags=["知识库"])


@router.post("", response_model=KBResponse)
async def create_kb(
    req: KBCreateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = KBService(db)
    return await service.create(
        user_id=user.id,
        name=req.name,
        description=req.description,
        chunk_size=req.chunk_size,
        chunk_overlap=req.chunk_overlap,
    )


@router.get("")
async def list_kbs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = KBService(db)
    items, total = await service.list_by_user(user.id, page, page_size)
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/{kb_id}")
async def get_kb(
    kb_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = KBService(db)
    return await service.get(kb_id, user.id)


@router.put("/{kb_id}")
async def update_kb(
    kb_id: str,
    req: KBUpdateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = KBService(db)
    return await service.update(
        kb_id, user.id,
        name=req.name,
        description=req.description,
        chunk_size=req.chunk_size,
        chunk_overlap=req.chunk_overlap,
    )


@router.delete("/{kb_id}")
async def delete_kb(
    kb_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = KBService(db)
    await service.delete(kb_id, user.id)
    return {"detail": "ok"}
