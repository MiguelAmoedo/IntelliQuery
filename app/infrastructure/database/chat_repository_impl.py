from typing import List, Optional
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.chat import Chat, Message, MessageRole, MessageType
from app.domain.repositories.chat_repository import IChatRepository
from app.infrastructure.database.models import ChatModel, MessageModel


class ChatRepository(IChatRepository):
    """Implementação do repositório de chats com SQLAlchemy."""

    def __init__(self, session: AsyncSession):
        self._session = session

    def _to_entity(self, model: ChatModel) -> Chat:
        return Chat(
            id=model.id,
            title=model.title,
            user_id=model.user_id,
            document_ids=model.document_ids or [],
            metadata=model.metadata_ or {},
            is_active=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def _to_message_entity(self, model: MessageModel) -> Message:
        return Message(
            id=model.id,
            chat_id=model.chat_id,
            role=MessageRole(model.role),
            content=model.content,
            message_type=MessageType(model.message_type),
            citations=model.citations or [],
            metadata=model.metadata_ or {},
            created_at=model.created_at,
            token_count=model.token_count,
        )

    async def create(self, chat: Chat) -> Chat:
        model = ChatModel(
            id=chat.id,
            title=chat.title,
            user_id=chat.user_id,
            document_ids=chat.document_ids,
            metadata_=chat.metadata,
            is_active=chat.is_active,
            created_at=chat.created_at,
            updated_at=chat.updated_at,
        )
        self._session.add(model)
        await self._session.flush()
        return self._to_entity(model)

    async def get_by_id(self, chat_id: UUID) -> Optional[Chat]:
        result = await self._session.execute(
            select(ChatModel).where(ChatModel.id == chat_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def get_all(
        self, user_id: Optional[UUID] = None, limit: int = 100, offset: int = 0
    ) -> List[Chat]:
        query = select(ChatModel).order_by(ChatModel.updated_at.desc())

        if user_id:
            query = query.where(ChatModel.user_id == user_id)

        result = await self._session.execute(
            query.limit(limit).offset(offset)
        )
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def update(self, chat: Chat) -> Chat:
        result = await self._session.execute(
            select(ChatModel).where(ChatModel.id == chat.id)
        )
        model = result.scalar_one()

        model.title = chat.title
        model.document_ids = chat.document_ids
        model.metadata_ = chat.metadata
        model.is_active = chat.is_active
        model.updated_at = chat.updated_at

        await self._session.flush()
        return self._to_entity(model)

    async def delete(self, chat_id: UUID) -> bool:
        result = await self._session.execute(
            delete(ChatModel).where(ChatModel.id == chat_id)
        )
        return result.rowcount > 0

    async def add_message(self, message: Message) -> Message:
        model = MessageModel(
            id=message.id,
            chat_id=message.chat_id,
            role=message.role.value,
            content=message.content,
            message_type=message.message_type.value,
            citations=message.citations,
            metadata_=message.metadata,
            created_at=message.created_at,
            token_count=message.token_count,
        )
        self._session.add(model)
        await self._session.flush()
        return self._to_message_entity(model)

    async def get_messages(self, chat_id: UUID, limit: int = 100) -> List[Message]:
        result = await self._session.execute(
            select(MessageModel)
            .where(MessageModel.chat_id == chat_id)
            .order_by(MessageModel.created_at.asc())
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._to_message_entity(m) for m in models]
