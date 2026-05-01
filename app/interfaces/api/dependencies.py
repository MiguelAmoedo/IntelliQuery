from fastapi import Depends, HTTPException, status
from typing import Optional

from app.infrastructure.database.database import get_db, AsyncSession
from app.infrastructure.database.document_repository_impl import (
    DocumentRepository,
    DocumentChunkRepository,
)
from app.infrastructure.database.chat_repository_impl import ChatRepository
from app.domain.repositories.document_repository import (
    IDocumentRepository,
    IDocumentChunkRepository,
)
from app.domain.repositories.chat_repository import IChatRepository


async def get_document_repository(
    db: AsyncSession = Depends(get_db),
) -> IDocumentRepository:
    return DocumentRepository(db)


async def get_document_chunk_repository(
    db: AsyncSession = Depends(get_db),
) -> IDocumentChunkRepository:
    return DocumentChunkRepository(db)


async def get_chat_repository(
    db: AsyncSession = Depends(get_db),
) -> IChatRepository:
    return ChatRepository(db)
