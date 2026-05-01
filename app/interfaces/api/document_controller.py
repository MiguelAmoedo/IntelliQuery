from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from fastapi.responses import JSONResponse

from app.domain.repositories.document_repository import IDocumentRepository
from app.domain.repositories.document_repository import IDocumentChunkRepository
from app.interfaces.api.dependencies import (
    get_document_repository,
    get_document_chunk_repository,
)
from app.application.use_cases.document_use_cases import (
    UploadDocumentUseCase,
    ListDocumentsUseCase,
    GetDocumentUseCase,
    DeleteDocumentUseCase,
)
from app.application.dto.document_dto import (
    DocumentResponseDTO,
    DocumentUploadResponseDTO,
    DocumentListResponseDTO,
)
from app.core.config.settings import get_settings
from app.core.logging.logger import get_logger

router = APIRouter(prefix="/documents", tags=["Documents"])
settings = get_settings()
logger = get_logger(__name__)


@router.post(
    "",
    response_model=DocumentUploadResponseDTO,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    document_repository: IDocumentRepository = Depends(get_document_repository),
):
    """Upload de documento para processamento."""

    # Valida tamanho
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Max size: {settings.MAX_UPLOAD_SIZE} bytes",
        )

    # Valida extensão
    ext = file.filename.lower().split(".")[-1]
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type. Allowed: {settings.ALLOWED_EXTENSIONS}",
        )

    use_case = UploadDocumentUseCase(document_repository)
    return await use_case.execute(
        file_content=content,
        filename=file.filename,
        mime_type=file.content_type or f"application/{ext}",
    )


@router.get("", response_model=DocumentListResponseDTO)
async def list_documents(
    limit: int = 100,
    offset: int = 0,
    document_repository: IDocumentRepository = Depends(get_document_repository),
):
    """Lista todos os documentos."""
    use_case = ListDocumentsUseCase(document_repository)
    return await use_case.execute(limit=limit, offset=offset)


@router.get("/{document_id}", response_model=DocumentResponseDTO)
async def get_document(
    document_id: UUID,
    document_repository: IDocumentRepository = Depends(get_document_repository),
):
    """Obtém um documento específico."""
    use_case = GetDocumentUseCase(document_repository)
    document = await use_case.execute(document_id)

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: UUID,
    document_repository: IDocumentRepository = Depends(get_document_repository),
    chunk_repository: IDocumentChunkRepository = Depends(get_document_chunk_repository),
):
    """Remove um documento."""
    use_case = DeleteDocumentUseCase(document_repository, chunk_repository)
    success = await use_case.execute(document_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return None
