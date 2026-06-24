"""问答路由 - SSE 流式聊天"""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.chat import ChatRequest
from app.services.chat_service import ChatService
from app.utils.sse import sse_event

router = APIRouter(prefix="/conversations", tags=["问答"])


@router.post("/{conv_id}/chat")
async def chat(
    conv_id: str,
    req: ChatRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """RAG 流式问答接口 (SSE)"""
    service = ChatService(db)

    async def event_stream():
        """SSE 事件流生成器"""
        async for chunk in service.chat_stream(
            conv_id=conv_id,
            question=req.question,
            kb_id=req.kb_id,
            user_id=user.id,
        ):
            event_type = chunk.get("type", "error")
            if event_type == "token":
                yield sse_event("token", {"content": chunk["content"]})
            elif event_type == "done":
                yield sse_event("done", {"sources": chunk.get("sources", [])})
            elif event_type == "error":
                yield sse_event("error", {"message": chunk.get("message", "未知错误")})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用 Nginx 缓冲
        },
    )
