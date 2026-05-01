from typing import List, Optional
from uuid import UUID, uuid4
import os

from app.domain.entities.document import (
    Document,
    DocumentStatus,
    DocumentType,
)
from app.domain.repositories.document_repository import (
    IDocumentRepository,
    IDocumentChunkRepository,
)
from app.domain.services.document_processor import DocumentProcessorService
from app.application.dto.document_dto import (
    DocumentCreateDTO,
    DocumentResponseDTO,
    DocumentUploadResponseDTO,
    DocumentListResponseDTO,
)
from app.core.config.settings import get_settings
from app.core.logging.logger import get_logger
from app.workers.tasks import process_document_task

logger = get_logger(__name__)
settings = get_settings()


class UploadDocumentUseCase:
    """Caso de uso para upload de documentos."""

    def __init__(self, document_repository: IDocumentRepository):
        self._repo = document_repository
        self._processor = DocumentProcessorService()

    async def execute(
        self, file_content: bytes, filename: str, mime_type: str
    ) -> DocumentUploadResponseDTO:
        logger.info("Executing upload document use case", filename=filename)

        # Determina o tipo de documento
        doc_type = self._get_document_type(filename, mime_type)

        # Cria diretório de uploads se não existir
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

        # Gera caminho do arquivo
        file_id = str(uuid4())
        file_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}_{filename}")

        # Salva arquivo
        with open(file_path, "wb") as f:
            f.write(file_content)

        # Cria entidade
        document = Document(
            filename=f"{file_id}_{filename}",
            original_name=filename,
            file_path=file_path,
            file_size=len(file_content),
            mime_type=mime_type,
            document_type=doc_type,
            status=DocumentStatus.PENDING,
        )

        # Salva no banco
        saved_doc = await self._repo.create(document)

        # Envia para processamento assíncrono
        process_document_task.delay(str(saved_doc.id))

        return DocumentUploadResponseDTO(
            document_id=saved_doc.id,
            message="Document uploaded successfully and queued for processing",
            status="pending",
        )

    def _get_document_type(self, filename: str, mime_type: str) -> DocumentType:
        ext = filename.lower().split(".")[-1]
        type_map = {
            "pdf": DocumentType.PDF,
            "docx": DocumentType.DOCX,
            "xlsx": DocumentType.XLSX,
            "xls": DocumentType.XLS,
            "csv": DocumentType.CSV,
        }
        return type_map.get(ext, DocumentType.PDF)


class ListDocumentsUseCase:
    """Caso de uso para listar documentos."""

    def __init__(self, document_repository: IDocumentRepository):
        self._repo = document_repository

    async def execute(
        self, limit: int = 100, offset: int = 0
    ) -> DocumentListResponseDTO:
        documents = await self._repo.get_all(limit=limit, offset=offset)

        return DocumentListResponseDTO(
            documents=[self._to_dto(doc) for doc in documents],
            total=len(documents),
            page=offset // limit + 1 if limit > 0 else 1,
            page_size=limit,
        )

    def _to_dto(self, doc: Document) -> DocumentResponseDTO:
        return DocumentResponseDTO(
            id=doc.id,
            filename=doc.filename,
            original_name=doc.original_name,
            file_size=doc.file_size,
            mime_type=doc.mime_type,
            document_type=doc.document_type.value,
            status=doc.status.value,
            content=None,  # Não retorna conteúdo completo na lista
            metadata=doc.metadata,
            created_at=doc.created_at,
            updated_at=doc.updated_at,
            processed_at=doc.processed_at,
            error_message=doc.error_message,
        )


class GetDocumentUseCase:
    """Caso de uso para obter um documento específico."""

    def __init__(self, document_repository: IDocumentRepository):
        self._repo = document_repository

    async def execute(self, document_id: UUID) -> Optional[DocumentResponseDTO]:
        doc = await self._repo.get_by_id(document_id)
        if not doc:
            return None

        return DocumentResponseDTO(
            id=doc.id,
            filename=doc.filename,
            original_name=doc.original_name,
            file_size=doc.file_size,
            mime_type=doc.mime_type,
            document_type=doc.document_type.value,
            status=doc.status.value,
            content=doc.content,
            metadata=doc.metadata,
            created_at=doc.created_at,
            updated_at=doc.updated_at,
            processed_at=doc.processed_at,
            error_message=doc.error_message,
        )


class DeleteDocumentUseCase:
    """Caso de uso para deletar um documento."""

    def __init__(
        self,
        document_repository: IDocumentRepository,
        chunk_repository: IDocumentChunkRepository,
    ):
        self._repo = document_repository
        self._chunk_repo = chunk_repository

    async def execute(self, document_id: UUID) -> bool:
        # Remove chunks primeiro
        await self._chunk_repo.delete_by_document_id(document_id)

        # Remove documento
        return await self._repo.delete(document_id)
