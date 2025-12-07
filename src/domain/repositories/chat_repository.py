"""
Chat Repository Interface

Defines the contract for storing and retrieving chat sessions.
"""

from abc import ABC, abstractmethod
from typing import List, Optional

from ..entities import ChatSession, Message


class IChatRepository(ABC):
    """
    Interface for chat session persistence.

    This abstracts the storage mechanism (file system, database, etc.)
    from the domain logic.

    Responsibilities:
    - Save/load chat sessions
    - Manage chat history
    - Search past conversations
    """

    @abstractmethod
    async def save_session(self, session: ChatSession) -> None:
        """
        Save a chat session.

        If session already exists (by ID), it should be updated.

        Args:
            session: ChatSession to save
        """
        pass

    @abstractmethod
    async def get_session_by_id(self, session_id: str) -> Optional[ChatSession]:
        """
        Retrieve a chat session by ID.

        Args:
            session_id: Session ID

        Returns:
            ChatSession if found, None otherwise
        """
        pass

    @abstractmethod
    async def list_sessions(
        self,
        limit: int = 20,
        offset: int = 0,
    ) -> List[ChatSession]:
        """
        List recent chat sessions.

        Returns sessions sorted by updated_at (newest first).

        Args:
            limit: Maximum number of sessions to return
            offset: Offset for pagination

        Returns:
            List of ChatSessions
        """
        pass

    @abstractmethod
    async def delete_session(self, session_id: str) -> None:
        """
        Delete a chat session.

        Args:
            session_id: Session ID to delete
        """
        pass

    @abstractmethod
    async def search_sessions(
        self,
        query: str,
        limit: int = 10,
    ) -> List[ChatSession]:
        """
        Search chat sessions by content.

        Searches in both user and assistant messages.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of matching ChatSessions
        """
        pass

    @abstractmethod
    async def add_message_to_session(
        self,
        session_id: str,
        message: Message,
    ) -> None:
        """
        Add a message to an existing session.

        Args:
            session_id: Session ID
            message: Message to add

        Raises:
            ValueError: If session not found
        """
        pass

    @abstractmethod
    async def get_session_message_count(self, session_id: str) -> int:
        """
        Get total message count for a session.

        Args:
            session_id: Session ID

        Returns:
            Number of messages
        """
        pass

    @abstractmethod
    async def clear_session_history(self, session_id: str) -> None:
        """
        Clear all messages from a session.

        Args:
            session_id: Session ID
        """
        pass

    @abstractmethod
    async def export_session(self, session_id: str) -> str:
        """
        Export session to a formatted string (e.g., markdown).

        Args:
            session_id: Session ID

        Returns:
            Formatted session content
        """
        pass
