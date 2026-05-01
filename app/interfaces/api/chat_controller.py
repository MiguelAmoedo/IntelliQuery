from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.domain.repositories.chat_repository import IChatRepository
from app.domain.repositories.document_repository import IDocumentRepository
from app.domain.repositories.document_repository import IDocumentChunkRepository
from app.interfaces.api.dependencies import (
    get_chat_repository,
    get_document_repository,
    get_document_chunk_repository,
)
from app.application.use_cases.chat_use_cases import (
    CreateChatUseCase,
    ListChatsUseCase,
    GetChatUseCase,
    QueryRAGUseCase,
    GetChatMessagesUseCase,
    AddDocumentToChatUseCase,
)
from app.application.dto.chat_dto import (
    ChatCreateDTO,
    ChatResponseDTO,
    ChatListResponseDTO,
    QueryRequestDTO,
    MessageResponseDTO,
    StreamChunkDTO,
)
from app.core.logging.logger import get_logger

router = APIRouter(prefix="/chats", tags=["Chats"])
logger = get_logger(__name__)


@router.post("", response_model=ChatResponseDTO, status_code=status.HTTP_201_CREATED)
async def create_chat(
    dto: ChatCreateDTO,
    chat_repository: IChatRepository = Depends(get_chat_repository),
):
    """Cria um novo chat."""
    use_case = CreateChatUseCase(chat_repository)
    return await use_case.execute(dto)


@router.get("", response_model=ChatListResponseDTO)
async def list_chats(
    user_id: Optional[UUID] = None,
    limit: int = 100,
    offset: int = 0,
    chat_repository: IChatRepository = Depends(get_chat_repository),
):
    """Lista todos os chats."""
    use_case = ListChatsUseCase(chat_repository)
    return await use_case.execute(user_id=user_id, limit=limit, offset=offset)


@router.get("/{chat_id}", response_model=ChatResponseDTO)
async def get_chat(
    chat_id: UUID,
    chat_repository: IChatRepository = Depends(get_chat_repository),
):
    """Obtém um chat específico."""
    use_case = GetChatUseCase(chat_repository)
    chat = await use_case.execute(chat_id)

    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat not found",
        )

    return chat


@router.get("/{chat_id}/messages", response_model=List[MessageResponseDTO])
async def get_chat_messages(
    chat_id: UUID,
    limit: int = 100,
    chat_repository: IChatRepository = Depends(get_chat_repository),
):
    """Obtém mensagens de um chat."""
    use_case = GetChatMessagesUseCase(chat_repository)
    return await use_case.execute(chat_id, limit=limit)


@router.post("/{chat_id}/documents/{document_id}")
async def add_document_to_chat(
    chat_id: UUID,
    document_id: UUID,
    chat_repository: IChatRepository = Depends(get_chat_repository),
    document_repository: IDocumentRepository = Depends(get_document_repository),
):
    """Adiciona um documento ao chat."""
    use_case = AddDocumentToChatUseCase(chat_repository, document_repository)

    try:
        await use_case.execute(chat_id, document_id)
        return {"message": "Document added to chat successfully"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.post("/query/stream")
async def query_stream(
    dto: QueryRequestDTO,
    chat_repository: IChatRepository = Depends(get_chat_repository),
    chunk_repository: IDocumentChunkRepository = Depends(get_document_chunk_repository),
):
    """Query RAG com streaming de resposta."""

    async def event_generator():
        use_case = QueryRAGUseCase(chat_repository, chunk_repository)

        async for chunk in use_case.execute(dto, stream=True):
            data = chunk.model_dump_json()
            yield f"data: {data}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
    )


@router.post("/query")
async def query(
    dto: QueryRequestDTO,
    chat_repository: IChatRepository = Depends(get_chat_repository),
    chunk_repository: IDocumentChunkRepository = Depends(get_document_chunk_repository),
):
    """Query RAG sem streaming (resposta completa)."""

    use_case = QueryRAGUseCase(chat_repository, chunk_repository)

    full_response = []
    citations = []
    chat_id = None

    async for chunk in use_case.execute(dto, stream=False):
        if chunk.type == "text":
            full_response.append(chunk.content or "")
        elif chunk.type == "citation":
            citations.append(chunk.citation)
        elif chunk.type == "done":
            # Extrai chat_id do contexto
            pass

    return {
        "answer": "".join(full_response),
        "citations": citations,
    }
