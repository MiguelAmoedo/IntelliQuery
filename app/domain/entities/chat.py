from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict
from uuid import UUID, uuid4


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class MessageType(str, Enum):
    TEXT = "text"
    DATA_ANALYSIS = "data_analysis"
    ERROR = "error"


@dataclass
class Message:
    """Entidade representando uma mensagem no chat."""

    id: UUID = field(default_factory=uuid4)
    chat_id: UUID = field(default_factory=uuid4)
    role: MessageRole = MessageRole.USER
    content: str = ""
    message_type: MessageType = MessageType.TEXT
    citations: List[Dict] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    token_count: Optional[int] = None


@dataclass
class Chat:
    """Entidade representando uma sessão de chat."""

    id: UUID = field(default_factory=uuid4)
    title: str = "Nova Conversa"
    user_id: Optional[UUID] = None
    document_ids: List[UUID] = field(default_factory=list)
    messages: List[Message] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def add_message(self, message: Message) -> None:
        self.messages.append(message)
        self.updated_at = datetime.utcnow()

    def add_document(self, document_id: UUID) -> None:
        if document_id not in self.document_ids:
            self.document_ids.append(document_id)
            self.updated_at = datetime.utcnow()

    def remove_document(self, document_id: UUID) -> None:
        if document_id in self.document_ids:
            self.document_ids.remove(document_id)
            self.updated_at = datetime.utcnow()
