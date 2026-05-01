from typing import List, Optional
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.document import Document, DocumentChunk, DocumentStatus
from app.domain.repositories.document_repository import (
    IDocumentRepository,
    IDocumentChunkRepository,
)
from app.infrastructure.database.models import DocumentModel, DocumentChunkModel


class DocumentRepository(IDocumentRepository):
    """Implementação do repositório de documentos com SQLAlchemy."""

    def __init__(self, session: AsyncSession):
        self._session = session

    def _to_entity(self, model: DocumentModel) -> Document:
        return Document(
            id=model.id,
            filename=model.filename,
            original_name=model.original_name,
            file_path=model.file_path,
            file_size=model.file_size,
            mime_type=model.mime_type,
            document_type=model.document_type,
            status=model.status,
            content=model.content,
            metadata=model.metadata_,
            created_at=model.created_at,
            updated_at=model.updated_at,
            processed_at=model.processed_at,
            error_message=model.error_message,
        )

    def _to_model(self, entity: Document) -> DocumentModel:
        return DocumentModel(
            id=entity.id,
            filename=entity.filename,
            original_name=entity.original_name,
            file_path=entity.file_path,
            file_size=entity.file_size,
            mime_type=entity.mime_type,
            document_type=entity.document_type.value,
            status=entity.status.value,
            content=entity.content,
            metadata_=entity.metadata,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            processed_at=entity.processed_at,
            error_message=entity.error_message,
        )

    async def create(self, document: Document) -> Document:
        model = self._to_model(document)
        self._session.add(model)
        await self._session.flush()
        return self._to_entity(model)

    async def get_by_id(self, document_id: UUID) -> Optional[Document]:
        result = await self._session.execute(
            select(DocumentModel).where(DocumentModel.id == document_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def get_all(self, limit: int = 100, offset: int = 0) -> List[Document]:
        result = await self._session.execute(
            select(DocumentModel)
            .order_by(DocumentModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def get_by_status(self, status: DocumentStatus) -> List[Document]:
        result = await self._session.execute(
            select(DocumentModel).where(DocumentModel.status == status.value)
        )
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def update(self, document: Document) -> Document:
        result = await self._session.execute(
            select(DocumentModel).where(DocumentModel.id == document.id)
        )
        model = result.scalar_one()

        model.filename = document.filename
        model.status = document.status.value
        model.content = document.content
        model.metadata_ = document.metadata
        model.updated_at = document.updated_at
        model.processed_at = document.processed_at
        model.error_message = document.error_message

        await self._session.flush()
        return self._to_entity(model)

    async def delete(self, document_id: UUID) -> bool:
        result = await self._session.execute(
            delete(DocumentModel).where(DocumentModel.id == document_id)
        )
        return result.rowcount > 0


class DocumentChunkRepository(IDocumentChunkRepository):
    """Implementação do repositório de chunks com SQLAlchemy e pgvector."""

    def __init__(self, session: AsyncSession):
        self._session = session

    def _to_entity(self, model: DocumentChunkModel) -> DocumentChunk:
        return DocumentChunk(
            id=model.id,
            document_id=model.document_id,
            content=model.content,
            chunk_index=model.chunk_index,
            start_char=model.start_char,
            end_char=model.end_char,
            embedding=model.embedding,
            metadata=model.metadata_,
            created_at=model.created_at,
        )

    async def create_batch(self, chunks: List[DocumentChunk]) -> List[DocumentChunk]:
        models = [
            DocumentChunkModel(
                id=chunk.id,
                document_id=chunk.document_id,
                content=chunk.content,
                chunk_index=chunk.chunk_index,
                start_char=chunk.start_char,
                end_char=chunk.end_char,
                embedding=chunk.embedding,
                metadata_=chunk.metadata,
                created_at=chunk.created_at,
            )
            for chunk in chunks
        ]
        self._session.add_all(models)
        await self._session.flush()
        return [self._to_entity(m) for m in models]

    async def get_by_document_id(self, document_id: UUID) -> List[DocumentChunk]:
        result = await self._session.execute(
            select(DocumentChunkModel)
            .where(DocumentChunkModel.document_id == document_id)
            .order_by(DocumentChunkModel.chunk_index)
        )
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def search_similar(
        self, embedding: List[float], top_k: int = 5, threshold: float = 0.7
    ) -> List[DocumentChunk]:
        # Busca por similaridade usando pgvector
        query = f"""
            SELECT * FROM document_chunks
            WHERE embedding IS NOT NULL
            ORDER BY embedding <=> '{embedding}'::vector
            LIMIT {top_k}
        """
        result = await self._session.execute(query)
        rows = result.fetchall()

        chunks = []
        for row in rows:
            if row.similarity >= threshold:
                chunk = DocumentChunk(
                    id=row.id,
                    document_id=row.document_id,
                    content=row.content,
                    chunk_index=row.chunk_index,
                    start_char=row.start_char,
                    end_char=row.end_char,
                    embedding=row.embedding,
                    metadata=row.metadata,
                    created_at=row.created_at,
                )
                chunks.append(chunk)

        return chunks

    async def delete_by_document_id(self, document_id: UUID) -> bool:
        result = await self._session.execute(
            delete(DocumentChunkModel).where(
                DocumentChunkModel.document_id == document_id
            )
        )
        return result.rowcount > 0
