"""文档 Schema"""

from pydantic import BaseModel
from datetime import datetime


class DocumentResponse(BaseModel):
    id: str
    kb_id: str
    filename: str
    file_type: str
    file_size: int
    status: str
    chunk_count: int
    error_message: str = ""
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    status: str
    task_id: str = ""  # Celery 任务ID
