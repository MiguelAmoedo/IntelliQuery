from datetime import datetime
from typing import Optional, Dict, List
from uuid import UUID

from pydantic import BaseModel, Field


class ChatCreateDTO(BaseModel):
    title: Optional[str] = "Nova Conversa"
    user_id: Optional[UUID] = None


class ChatUpdateDTO(BaseModel):
    title: Optional[str] = None
    is_active: Optional[bool] = None


class ChatResponseDTO(BaseModel):
    id: UUID
    title: str
    user_id: Optional[UUID] = None
    document_ids: List[UUID]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MessageCreateDTO(BaseModel):
    chat_id: UUID
    content: str
    role: str = "user"


class MessageResponseDTO(BaseModel):
    id: UUID
    chat_id: UUID
    role: str
    content: str
    message_type: str
    citations: List[Dict]
    metadata: Dict
    created_at: datetime

    class Config:
        from_attributes = True


class QueryRequestDTO(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    chat_id: Optional[UUID] = None
    document_ids: Optional[List[UUID]] = None


class QueryResponseDTO(BaseModel):
    answer: str
    citations: List[Dict]
    chat_id: UUID
    message_id: UUID


class StreamChunkDTO(BaseModel):
    type: str  # "text", "citation", "done", "error"
    content: Optional[str] = None
    citation: Optional[Dict] = None
    error: Optional[str] = None


class ChatListResponseDTO(BaseModel):
    chats: List[ChatResponseDTO]
    total: int
    page: int
    page_size: int
