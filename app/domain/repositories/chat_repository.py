from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from app.domain.entities.chat import Chat, Message


class IChatRepository(ABC):
    """Interface para repositório de chats."""

    @abstractmethod
    async def create(self, chat: Chat) -> Chat:
        """Cria um novo chat."""
        pass

    @abstractmethod
    async def get_by_id(self, chat_id: UUID) -> Optional[Chat]:
        """Busca um chat pelo ID."""
        pass

    @abstractmethod
    async def get_all(
        self, user_id: Optional[UUID] = None, limit: int = 100, offset: int = 0
    ) -> List[Chat]:
        """Lista todos os chats."""
        pass

    @abstractmethod
    async def update(self, chat: Chat) -> Chat:
        """Atualiza um chat."""
        pass

    @abstractmethod
    async def delete(self, chat_id: UUID) -> bool:
        """Remove um chat."""
        pass

    @abstractmethod
    async def add_message(self, message: Message) -> Message:
        """Adiciona uma mensagem ao chat."""
        pass

    @abstractmethod
    async def get_messages(self, chat_id: UUID, limit: int = 100) -> List[Message]:
        """Busca mensagens de um chat."""
        pass
