"""对话 & 问答 Schema"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ConversationCreate(BaseModel):
    kb_id: str = Field(..., min_length=1)
    title: str = "新对话"


class ConversationResponse(BaseModel):
    id: str
    user_id: str
    kb_id: Optional[str] = None
    title: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4096)
    kb_id: str = Field(..., min_length=1)


class SourceItem(BaseModel):
    doc_name: str
    page_number: int = 0
    content_snippet: str
    score: float = 0.0


class MessageResponse(BaseModel):
    id: str
    conv_id: str
    role: str
    content: str
    sources: list[SourceItem] = []
    created_at: datetime

    class Config:
        from_attributes = True
