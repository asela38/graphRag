"""
Chat Entities

Represents chat sessions and messages. ChatSession is an aggregate root that
manages a collection of messages.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional
import uuid

from ..enums import MessageRole, RetrievalMethod


@dataclass
class Message:
    """
    A single message in a chat conversation.

    Messages have a role (user, assistant, system) and content.
    Assistant messages may include source attribution showing which
    documents/chunks were used to generate the response.

    Attributes:
        id: Unique identifier
        role: Who sent the message (user, assistant, system)
        content: Message text content
        timestamp: When the message was created
        source_ids: IDs of chunks/documents used (for assistant messages)
        retrieval_method: How context was retrieved (for assistant messages)
        metadata: Additional metadata (e.g., token count, model used)
    """

    id: str
    role: MessageRole
    content: str
    timestamp: datetime
    source_ids: List[str] = field(default_factory=list)
    retrieval_method: Optional[RetrievalMethod] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        role: MessageRole,
        content: str,
        source_ids: Optional[List[str]] = None,
        retrieval_method: Optional[RetrievalMethod] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> "Message":
        """
        Factory method to create a new message.

        Args:
            role: Message role (user, assistant, system)
            content: Message content
            source_ids: Optional list of source chunk/document IDs
            retrieval_method: Optional retrieval method used
            metadata: Optional metadata

        Returns:
            New Message instance
        """
        return cls(
            id=str(uuid.uuid4()),
            role=role,
            content=content,
            timestamp=datetime.now(),
            source_ids=source_ids or [],
            retrieval_method=retrieval_method,
            metadata=metadata or {},
        )

    @classmethod
    def user_message(cls, content: str) -> "Message":
        """
        Convenience method to create a user message.

        Args:
            content: Message content

        Returns:
            New user Message
        """
        return cls.create(role=MessageRole.USER, content=content)

    @classmethod
    def assistant_message(
        cls,
        content: str,
        source_ids: Optional[List[str]] = None,
        retrieval_method: Optional[RetrievalMethod] = None,
    ) -> "Message":
        """
        Convenience method to create an assistant message.

        Args:
            content: Response content
            source_ids: Source chunk/document IDs
            retrieval_method: How context was retrieved

        Returns:
            New assistant Message
        """
        return cls.create(
            role=MessageRole.ASSISTANT,
            content=content,
            source_ids=source_ids,
            retrieval_method=retrieval_method,
        )

    def has_sources(self) -> bool:
        """Check if message has source attribution"""
        return len(self.source_ids) > 0

    def validate(self) -> bool:
        """
        Validate business rules.

        Returns:
            True if valid

        Raises:
            ValueError: If validation fails
        """
        if not self.content or len(self.content.strip()) == 0:
            raise ValueError("Message content cannot be empty")

        # System messages shouldn't have sources
        if self.role == MessageRole.SYSTEM and self.has_sources():
            raise ValueError("System messages should not have source attribution")

        return True

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "role": self.role.value,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "source_ids": self.source_ids,
            "retrieval_method": self.retrieval_method.value if self.retrieval_method else None,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        """Create Message from dictionary"""
        return cls(
            id=data["id"],
            role=MessageRole(data["role"]),
            content=data["content"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            source_ids=data.get("source_ids", []),
            retrieval_method=RetrievalMethod(data["retrieval_method"]) if data.get("retrieval_method") else None,
            metadata=data.get("metadata", {}),
        )

    def __repr__(self) -> str:
        """String representation"""
        preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        sources = f", sources={len(self.source_ids)}" if self.has_sources() else ""
        return f"Message(role={self.role.value}, preview='{preview}'{sources})"


@dataclass
class ChatSession:
    """
    Chat session aggregate root.

    A ChatSession manages a collection of messages in a conversation.
    It enforces business rules like message ordering and provides
    methods for retrieving conversation history.

    This is an aggregate root in DDD terms - it's the entry point for
    accessing and modifying the message collection.

    Attributes:
        id: Unique identifier
        title: Session title (auto-generated or user-provided)
        messages: List of messages in chronological order
        created_at: When the session was created
        updated_at: Last message timestamp
        metadata: Additional metadata (e.g., user preferences)
    """

    id: str
    title: str
    messages: List[Message]
    created_at: datetime
    updated_at: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> "ChatSession":
        """
        Factory method to create a new chat session.

        Args:
            title: Optional session title
            metadata: Optional metadata

        Returns:
            New ChatSession instance
        """
        now = datetime.now()
        return cls(
            id=str(uuid.uuid4()),
            title=title or f"Chat {now.strftime('%Y-%m-%d %H:%M')}",
            messages=[],
            created_at=now,
            updated_at=now,
            metadata=metadata or {},
        )

    def add_message(self, message: Message) -> None:
        """
        Add a message to the session.

        Args:
            message: Message to add

        Raises:
            ValueError: If message validation fails
        """
        message.validate()
        self.messages.append(message)
        self.updated_at = datetime.now()

    def get_recent_messages(self, limit: int = 10) -> List[Message]:
        """
        Get the most recent messages.

        Args:
            limit: Maximum number of messages to return

        Returns:
            List of recent messages (newest last)
        """
        return self.messages[-limit:] if len(self.messages) > limit else self.messages

    def get_messages_by_role(self, role: MessageRole) -> List[Message]:
        """
        Get all messages with a specific role.

        Args:
            role: Message role to filter by

        Returns:
            List of messages with that role
        """
        return [msg for msg in self.messages if msg.role == role]

    def get_conversation_context(self, max_messages: int = 10) -> str:
        """
        Get conversation context as formatted string.

        Useful for providing conversation history to LLMs.

        Args:
            max_messages: Maximum number of recent messages to include

        Returns:
            Formatted conversation history
        """
        recent = self.get_recent_messages(max_messages)
        context_parts = []

        for msg in recent:
            role_label = msg.role.value.upper()
            context_parts.append(f"{role_label}: {msg.content}")

        return "\n\n".join(context_parts)

    def clear_history(self) -> None:
        """
        Clear all messages from the session.

        This is a destructive operation - use with caution.
        """
        self.messages.clear()
        self.updated_at = datetime.now()

    def message_count(self) -> int:
        """Get total number of messages"""
        return len(self.messages)

    def user_message_count(self) -> int:
        """Get number of user messages"""
        return len(self.get_messages_by_role(MessageRole.USER))

    def assistant_message_count(self) -> int:
        """Get number of assistant messages"""
        return len(self.get_messages_by_role(MessageRole.ASSISTANT))

    def validate(self) -> bool:
        """
        Validate business rules.

        Returns:
            True if valid

        Raises:
            ValueError: If validation fails
        """
        if not self.title or len(self.title.strip()) == 0:
            raise ValueError("Chat session title cannot be empty")

        # Validate all messages
        for msg in self.messages:
            msg.validate()

        # Ensure messages are in chronological order
        for i in range(1, len(self.messages)):
            if self.messages[i].timestamp < self.messages[i - 1].timestamp:
                raise ValueError("Messages must be in chronological order")

        return True

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "title": self.title,
            "messages": [msg.to_dict() for msg in self.messages],
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChatSession":
        """Create ChatSession from dictionary"""
        return cls(
            id=data["id"],
            title=data["title"],
            messages=[Message.from_dict(msg) for msg in data["messages"]],
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            metadata=data.get("metadata", {}),
        )

    def __repr__(self) -> str:
        """String representation"""
        return (
            f"ChatSession(title='{self.title}', "
            f"messages={len(self.messages)}, "
            f"updated={self.updated_at.strftime('%Y-%m-%d %H:%M')})"
        )
