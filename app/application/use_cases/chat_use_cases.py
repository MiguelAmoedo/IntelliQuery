from typing import List, Optional, AsyncGenerator
from uuid import UUID, uuid4

from app.domain.entities.chat import Chat, Message, MessageRole, MessageType
from app.domain.repositories.chat_repository import IChatRepository
from app.domain.repositories.document_repository import IDocumentChunkRepository
from app.infrastructure.llm.ollama_client import OllamaClient
from app.infrastructure.cache.redis_cache import cache
from app.application.dto.chat_dto import (
    ChatCreateDTO,
    ChatResponseDTO,
    ChatListResponseDTO,
    MessageCreateDTO,
    MessageResponseDTO,
    QueryRequestDTO,
    StreamChunkDTO,
)
from app.core.logging.logger import get_logger
from app.core.config.settings import get_settings

logger = get_logger(__name__)
settings = get_settings()


class CreateChatUseCase:
    """Caso de uso para criar um novo chat."""

    def __init__(self, chat_repository: IChatRepository):
        self._repo = chat_repository

    async def execute(self, dto: ChatCreateDTO) -> ChatResponseDTO:
        chat = Chat(
            id=uuid4(),
            title=dto.title or "Nova Conversa",
            user_id=dto.user_id,
        )
        saved = await self._repo.create(chat)

        return ChatResponseDTO(
            id=saved.id,
            title=saved.title,
            user_id=saved.user_id,
            document_ids=saved.document_ids,
            is_active=saved.is_active,
            created_at=saved.created_at,
            updated_at=saved.updated_at,
        )


class ListChatsUseCase:
    """Caso de uso para listar chats."""

    def __init__(self, chat_repository: IChatRepository):
        self._repo = chat_repository

    async def execute(
        self, user_id: Optional[UUID] = None, limit: int = 100, offset: int = 0
    ) -> ChatListResponseDTO:
        chats = await self._repo.get_all(user_id=user_id, limit=limit, offset=offset)

        return ChatListResponseDTO(
            chats=[
                ChatResponseDTO(
                    id=c.id,
                    title=c.title,
                    user_id=c.user_id,
                    document_ids=c.document_ids,
                    is_active=c.is_active,
                    created_at=c.created_at,
                    updated_at=c.updated_at,
                )
                for c in chats
            ],
            total=len(chats),
            page=offset // limit + 1 if limit > 0 else 1,
            page_size=limit,
        )


class GetChatUseCase:
    """Caso de uso para obter um chat específico com mensagens."""

    def __init__(self, chat_repository: IChatRepository):
        self._repo = chat_repository

    async def execute(self, chat_id: UUID) -> Optional[ChatResponseDTO]:
        chat = await self._repo.get_by_id(chat_id)
        if not chat:
            return None

        return ChatResponseDTO(
            id=chat.id,
            title=chat.title,
            user_id=chat.user_id,
            document_ids=chat.document_ids,
            is_active=chat.is_active,
            created_at=chat.created_at,
            updated_at=chat.updated_at,
        )


class QueryRAGUseCase:
    """Caso de uso para consulta RAG com streaming."""

    def __init__(
        self,
        chat_repository: IChatRepository,
        chunk_repository: IDocumentChunkRepository,
    ):
        self._chat_repo = chat_repository
        self._chunk_repo = chunk_repository
        self._llm = OllamaClient()

    async def execute(
        self, dto: QueryRequestDTO, stream: bool = True
    ) -> AsyncGenerator[StreamChunkDTO, None]:
        # Obtém ou cria chat
        if dto.chat_id:
            chat = await self._chat_repo.get_by_id(dto.chat_id)
            if not chat:
                raise ValueError("Chat not found")
        else:
            chat = Chat(id=uuid4(), title=dto.query[:50])
            chat = await self._chat_repo.create(chat)

        # Salva mensagem do usuário
        user_message = Message(
            id=uuid4(),
            chat_id=chat.id,
            role=MessageRole.USER,
            content=dto.query,
        )
        await self._chat_repo.add_message(user_message)

        # Busca chunks relevantes
        query_embedding = await self._llm.generate_embedding(dto.query)
        relevant_chunks = await self._chunk_repo.search_similar(
            embedding=query_embedding,
            top_k=settings.TOP_K_RETRIEVAL,
            threshold=settings.SIMILARITY_THRESHOLD,
        )

        # Prepara contexto
        context = self._build_context(relevant_chunks)
        citations = self._build_citations(relevant_chunks)

        # Prepara mensagens para LLM
        messages = [
            {
                "role": "system",
                "content": f"""Você é um assistente inteligente que responde perguntas baseadas exclusivamente nos documentos fornecidos.
Use apenas a informação presente no contexto abaixo para responder. Se a informação não estiver disponível, diga que não encontrou a resposta nos documentos.

Contexto:
{context}""",
            },
            {"role": "user", "content": dto.query},
        ]

        # Gera resposta streaming
        full_response = []

        try:
            async for chunk in self._llm.generate_chat(messages, stream=True):
                full_response.append(chunk)
                yield StreamChunkDTO(type="text", content=chunk)

            # Envia citações
            for citation in citations:
                yield StreamChunkDTO(type="citation", citation=citation)

            # Salva mensagem do assistente
            assistant_message = Message(
                id=uuid4(),
                chat_id=chat.id,
                role=MessageRole.ASSISTANT,
                content="".join(full_response),
                citations=citations,
            )
            await self._chat_repo.add_message(assistant_message)

            yield StreamChunkDTO(type="done", content="Resposta completa")

        except Exception as e:
            logger.error("Error in RAG query", error=str(e))
            yield StreamChunkDTO(type="error", error=str(e))

    def _build_context(self, chunks) -> str:
        """Constrói o contexto a partir dos chunks."""
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            context_parts.append(f"[Documento {i}]:\n{chunk.content}\n")
        return "\n".join(context_parts)

    def _build_citations(self, chunks) -> List[dict]:
        """Constrói as citações para a resposta."""
        return [
            {
                "chunk_id": str(chunk.id),
                "document_id": str(chunk.document_id),
                "content_preview": chunk.content[:200] + "...",
                "index": i + 1,
            }
            for i, chunk in enumerate(chunks)
        ]


class AddDocumentToChatUseCase:
    """Caso de uso para adicionar documento a um chat."""

    def __init__(
        self,
        chat_repository: IChatRepository,
        document_repository,
    ):
        self._chat_repo = chat_repository
        self._doc_repo = document_repository

    async def execute(self, chat_id: UUID, document_id: UUID) -> bool:
        chat = await self._chat_repo.get_by_id(chat_id)
        if not chat:
            raise ValueError("Chat not found")

        # Verifica se documento existe
        doc = await self._doc_repo.get_by_id(document_id)
        if not doc:
            raise ValueError("Document not found")

        chat.add_document(document_id)
        await self._chat_repo.update(chat)
        return True


class GetChatMessagesUseCase:
    """Caso de uso para obter mensagens de um chat."""

    def __init__(self, chat_repository: IChatRepository):
        self._repo = chat_repository

    async def execute(
        self, chat_id: UUID, limit: int = 100
    ) -> List[MessageResponseDTO]:
        messages = await self._repo.get_messages(chat_id, limit=limit)

        return [
            MessageResponseDTO(
                id=m.id,
                chat_id=m.chat_id,
                role=m.role.value,
                content=m.content,
                message_type=m.message_type.value,
                citations=m.citations,
                metadata=m.metadata,
                created_at=m.created_at,
            )
            for m in messages
        ]
