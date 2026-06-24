"""知识库 Schema"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class KBCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    description: str = ""
    chunk_size: int = Field(default=500, ge=100, le=2000)
    chunk_overlap: int = Field(default=50, ge=0, le=500)


class KBUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    chunk_size: Optional[int] = None
    chunk_overlap: Optional[int] = None


class KBResponse(BaseModel):
    id: str
    name: str
    description: str
    owner_id: str
    chunk_size: int
    chunk_overlap: int
    document_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
