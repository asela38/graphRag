"""
Chat Service

Manages chat sessions and integrates with GraphRAG for answering.
"""

import logging
from typing import Optional, AsyncIterator

from ...domain.entities import ChatSession, Message
from ...domain.enums import MessageRole, RetrievalMethod
from ...domain.repositories import IChatRepository
from .graphrag_service import GraphRAGService


logger = logging.getLogger(__name__)


class ChatService:
    """
    Application service for chat management.

    Handles:
    1. Chat session lifecycle
    2. Message management
    3. Integration with GraphRAG for answering
    4. Conversation history
    """

    def __init__(
        self,
        chat_repo: IChatRepository,
        graphrag_service: GraphRAGService,
    ):
        """
        Initialize chat service.

        Args:
            chat_repo: Chat repository
            graphrag_service: GraphRAG service for answering
        """
        self.chat_repo = chat_repo
        self.graphrag_service = graphrag_service

        logger.info("Chat service initialized")

    async def create_session(self, title: Optional[str] = None) -> ChatSession:
        """
        Create a new chat session.

        Args:
            title: Optional session title

        Returns:
            New ChatSession
        """
        session = ChatSession.create(title=title)
        await self.chat_repo.save_session(session)

        logger.info(f"Created chat session: {session.id}")
        return session

    async def get_session(self, session_id: str) -> Optional[ChatSession]:
        """
        Get a chat session by ID.

        Args:
            session_id: Session ID

        Returns:
            ChatSession if found, None otherwise
        """
        return await self.chat_repo.get_session_by_id(session_id)

    async def list_sessions(self, limit: int = 20) -> list[ChatSession]:
        """
        List recent chat sessions.

        Args:
            limit: Maximum number of sessions

        Returns:
            List of chat sessions
        """
        return await self.chat_repo.list_sessions(limit=limit)

    async def delete_session(self, session_id: str) -> None:
        """
        Delete a chat session.

        Args:
            session_id: Session ID
        """
        await self.chat_repo.delete_session(session_id)
        logger.info(f"Deleted chat session: {session_id}")

    async def send_message(
        self,
        session_id: str,
        content: str,
    ) -> Message:
        """
        Send a user message and get AI response.

        Args:
            session_id: Session ID
            content: User message content

        Returns:
            Assistant's response message
        """
        logger.info(f"Processing message in session {session_id}")

        # Get session
        session = await self.chat_repo.get_session_by_id(session_id)
        if not session:
            raise ValueError(f"Chat session {session_id} not found")

        # Create user message
        user_message = Message.user_message(content)
        session.add_message(user_message)

        # Get conversation history for context
        history = self._prepare_conversation_history(session)

        # Query GraphRAG
        answer, retrieval_context = await self.graphrag_service.query(
            question=content,
            conversation_history=history,
        )

        # Create assistant message
        assistant_message = Message.assistant_message(
            content=answer,
            source_ids=retrieval_context.chunk_ids,
            retrieval_method=retrieval_context.retrieval_method,
        )
        session.add_message(assistant_message)

        # Save session
        await self.chat_repo.save_session(session)

        logger.info(f"Message processed in session {session_id}")
        return assistant_message

    async def send_message_stream(
        self,
        session_id: str,
        content: str,
    ) -> AsyncIterator[tuple[str, Optional[Message]]]:
        """
        Send a user message and stream AI response.

        Args:
            session_id: Session ID
            content: User message content

        Yields:
            Tuples of (answer_token, final_message)
            final_message is None until the last token
        """
        logger.info(f"Processing streaming message in session {session_id}")

        # Get session
        session = await self.chat_repo.get_session_by_id(session_id)
        if not session:
            raise ValueError(f"Chat session {session_id} not found")

        # Create user message
        user_message = Message.user_message(content)
        session.add_message(user_message)

        # Get conversation history
        history = self._prepare_conversation_history(session)

        # Stream answer from GraphRAG
        full_answer = ""
        retrieval_context = None

        async for token, context in self.graphrag_service.query_stream(
            question=content,
            conversation_history=history,
        ):
            full_answer += token
            if context:
                retrieval_context = context

            # Yield token without final message
            yield token, None

        # Create assistant message with full answer
        assistant_message = Message.assistant_message(
            content=full_answer,
            source_ids=retrieval_context.chunk_ids if retrieval_context else [],
            retrieval_method=retrieval_context.retrieval_method if retrieval_context else None,
        )
        session.add_message(assistant_message)

        # Save session
        await self.chat_repo.save_session(session)

        # Yield final message
        yield "", assistant_message

        logger.info(f"Streaming message processed in session {session_id}")

    def _prepare_conversation_history(
        self,
        session: ChatSession,
        max_messages: int = 10,
    ) -> list[dict]:
        """
        Prepare conversation history for LLM.

        Args:
            session: Chat session
            max_messages: Maximum messages to include

        Returns:
            List of message dicts for LLM
        """
        recent_messages = session.get_recent_messages(max_messages)

        history = []
        for msg in recent_messages:
            history.append({
                "role": msg.role.value,
                "content": msg.content,
            })

        return history

    async def clear_session_history(self, session_id: str) -> None:
        """
        Clear all messages from a session.

        Args:
            session_id: Session ID
        """
        await self.chat_repo.clear_session_history(session_id)
        logger.info(f"Cleared history for session {session_id}")

    async def export_session(self, session_id: str) -> str:
        """
        Export session to markdown.

        Args:
            session_id: Session ID

        Returns:
            Markdown formatted session
        """
        return await self.chat_repo.export_session(session_id)

    async def search_sessions(self, query: str, limit: int = 10) -> list[ChatSession]:
        """
        Search chat sessions.

        Args:
            query: Search query
            limit: Maximum results

        Returns:
            List of matching sessions
        """
        return await self.chat_repo.search_sessions(query, limit)
