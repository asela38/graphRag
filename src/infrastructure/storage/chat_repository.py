"""
File-based Chat Repository Implementation

Stores chat sessions as JSON files in a directory.
"""

import json
import logging
from pathlib import Path
from typing import List, Optional

from ...domain.entities import ChatSession, Message
from ...domain.repositories import IChatRepository


logger = logging.getLogger(__name__)


class FileChatRepository(IChatRepository):
    """
    File-based implementation of chat repository.

    Stores each chat session as a separate JSON file.
    Simple and suitable for single-user applications.
    """

    def __init__(self, storage_dir: str = "data/chat_sessions"):
        """
        Initialize file-based chat repository.

        Args:
            storage_dir: Directory to store chat session files
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"File chat repository initialized at {self.storage_dir}")

    def _get_session_path(self, session_id: str) -> Path:
        """Get file path for a session"""
        return self.storage_dir / f"{session_id}.json"

    async def save_session(self, session: ChatSession) -> None:
        """Save a chat session to file"""
        session_path = self._get_session_path(session.id)

        try:
            # Validate before saving
            session.validate()

            # Convert to dict and save
            session_data = session.to_dict()

            with open(session_path, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)

            logger.debug(f"Saved chat session: {session.id}")

        except Exception as e:
            logger.error(f"Failed to save chat session {session.id}: {e}")
            raise

    async def get_session_by_id(self, session_id: str) -> Optional[ChatSession]:
        """Retrieve a chat session by ID"""
        session_path = self._get_session_path(session_id)

        if not session_path.exists():
            return None

        try:
            with open(session_path, 'r', encoding='utf-8') as f:
                session_data = json.load(f)

            session = ChatSession.from_dict(session_data)
            return session

        except Exception as e:
            logger.error(f"Failed to load chat session {session_id}: {e}")
            return None

    async def list_sessions(
        self,
        limit: int = 20,
        offset: int = 0,
    ) -> List[ChatSession]:
        """List recent chat sessions"""
        # Get all session files
        session_files = list(self.storage_dir.glob("*.json"))

        # Sort by modification time (newest first)
        session_files.sort(key=lambda p: p.stat().st_mtime, reverse=True)

        # Apply pagination
        session_files = session_files[offset:offset + limit]

        # Load sessions
        sessions = []
        for session_file in session_files:
            try:
                with open(session_file, 'r', encoding='utf-8') as f:
                    session_data = json.load(f)
                    session = ChatSession.from_dict(session_data)
                    sessions.append(session)
            except Exception as e:
                logger.warning(f"Failed to load session {session_file}: {e}")
                continue

        logger.debug(f"Listed {len(sessions)} chat sessions")
        return sessions

    async def delete_session(self, session_id: str) -> None:
        """Delete a chat session"""
        session_path = self._get_session_path(session_id)

        if not session_path.exists():
            logger.warning(f"Chat session {session_id} not found for deletion")
            return

        try:
            session_path.unlink()
            logger.info(f"Deleted chat session: {session_id}")

        except Exception as e:
            logger.error(f"Failed to delete chat session {session_id}: {e}")
            raise

    async def search_sessions(
        self,
        query: str,
        limit: int = 10,
    ) -> List[ChatSession]:
        """Search chat sessions by content"""
        query_lower = query.lower()
        matching_sessions = []

        # Search through all sessions
        for session_file in self.storage_dir.glob("*.json"):
            try:
                with open(session_file, 'r', encoding='utf-8') as f:
                    session_data = json.load(f)

                # Search in title and messages
                title = session_data.get("title", "").lower()
                if query_lower in title:
                    session = ChatSession.from_dict(session_data)
                    matching_sessions.append(session)
                    continue

                # Search in message content
                for message in session_data.get("messages", []):
                    content = message.get("content", "").lower()
                    if query_lower in content:
                        session = ChatSession.from_dict(session_data)
                        matching_sessions.append(session)
                        break

            except Exception as e:
                logger.warning(f"Failed to search in session {session_file}: {e}")
                continue

            # Stop if we have enough results
            if len(matching_sessions) >= limit:
                break

        logger.debug(f"Found {len(matching_sessions)} sessions matching '{query}'")
        return matching_sessions[:limit]

    async def add_message_to_session(
        self,
        session_id: str,
        message: Message,
    ) -> None:
        """Add a message to an existing session"""
        session = await self.get_session_by_id(session_id)

        if not session:
            raise ValueError(f"Chat session {session_id} not found")

        session.add_message(message)
        await self.save_session(session)

        logger.debug(f"Added message to session {session_id}")

    async def get_session_message_count(self, session_id: str) -> int:
        """Get total message count for a session"""
        session = await self.get_session_by_id(session_id)

        if not session:
            return 0

        return session.message_count()

    async def clear_session_history(self, session_id: str) -> None:
        """Clear all messages from a session"""
        session = await self.get_session_by_id(session_id)

        if not session:
            raise ValueError(f"Chat session {session_id} not found")

        session.clear_history()
        await self.save_session(session)

        logger.info(f"Cleared history for session {session_id}")

    async def export_session(self, session_id: str) -> str:
        """Export session to markdown format"""
        session = await self.get_session_by_id(session_id)

        if not session:
            raise ValueError(f"Chat session {session_id} not found")

        # Build markdown
        lines = [
            f"# {session.title}",
            f"\n**Created:** {session.created_at.strftime('%Y-%m-%d %H:%M')}",
            f"**Updated:** {session.updated_at.strftime('%Y-%m-%d %H:%M')}",
            f"**Messages:** {session.message_count()}\n",
            "---\n",
        ]

        for message in session.messages:
            role_label = message.role.value.upper()
            timestamp = message.timestamp.strftime('%H:%M:%S')

            lines.append(f"## {role_label} ({timestamp})\n")
            lines.append(f"{message.content}\n")

            if message.has_sources():
                lines.append(f"\n*Sources: {len(message.source_ids)} documents*\n")

            lines.append("---\n")

        return "\n".join(lines)
