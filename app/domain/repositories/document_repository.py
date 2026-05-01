from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from app.domain.entities.document import Document, DocumentChunk, DocumentStatus


class IDocumentRepository(ABC):
    """Interface para repositório de documentos."""

    @abstractmethod
    async def create(self, document: Document) -> Document:
        """Cria um novo documento."""
        pass

    @abstractmethod
    async def get_by_id(self, document_id: UUID) -> Optional[Document]:
        """Busca um documento pelo ID."""
        pass

    @abstractmethod
    async def get_all(self, limit: int = 100, offset: int = 0) -> List[Document]:
        """Lista todos os documentos."""
        pass

    @abstractmethod
    async def get_by_status(self, status: DocumentStatus) -> List[Document]:
        """Busca documentos por status."""
        pass

    @abstractmethod
    async def update(self, document: Document) -> Document:
        """Atualiza um documento."""
        pass

    @abstractmethod
    async def delete(self, document_id: UUID) -> bool:
        """Remove um documento."""
        pass


class IDocumentChunkRepository(ABC):
    """Interface para repositório de chunks de documentos."""

    @abstractmethod
    async def create_batch(self, chunks: List[DocumentChunk]) -> List[DocumentChunk]:
        """Cria múltiplos chunks em batch."""
        pass

    @abstractmethod
    async def get_by_document_id(self, document_id: UUID) -> List[DocumentChunk]:
        """Busca chunks por documento."""
        pass

    @abstractmethod
    async def search_similar(
        self, embedding: List[float], top_k: int = 5, threshold: float = 0.7
    ) -> List[DocumentChunk]:
        """Busca chunks similares via similaridade vetorial."""
        pass

    @abstractmethod
    async def delete_by_document_id(self, document_id: UUID) -> bool:
        """Remove todos os chunks de um documento."""
        pass
