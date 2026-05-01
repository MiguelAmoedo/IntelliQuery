from datetime import datetime
from typing import Optional, Dict, List
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentCreateDTO(BaseModel):
    filename: str
    original_name: str
    file_path: str
    file_size: int
    mime_type: str
    document_type: str


class DocumentResponseDTO(BaseModel):
    id: UUID
    filename: str
    original_name: str
    file_size: int
    mime_type: str
    document_type: str
    status: str
    content: Optional[str] = None
    metadata: Dict
    created_at: datetime
    updated_at: datetime
    processed_at: Optional[datetime] = None
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


class DocumentUploadResponseDTO(BaseModel):
    document_id: UUID
    message: str
    status: str


class DocumentChunkDTO(BaseModel):
    id: UUID
    document_id: UUID
    content: str
    chunk_index: int
    metadata: Dict


class DocumentListResponseDTO(BaseModel):
    documents: List[DocumentResponseDTO]
    total: int
    page: int
    page_size: int
