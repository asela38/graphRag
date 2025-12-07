"""
Unit tests for domain entities

Tests the core business logic without any infrastructure dependencies.
"""

import pytest
from datetime import datetime

from src.domain.entities import Document, Entity, Chunk, ChatSession, Message
from src.domain.enums import SourceType, EntityType, MessageRole


class TestDocument:
    """Test Document entity"""

    def test_create_document(self):
        """Test document creation with factory method"""
        doc = Document.create(
            content="Test content",
            source_type=SourceType.PDF,
            chunk_count=5,
            filename="test.pdf",
        )

        assert doc.id is not None
        assert doc.content == "Test content"
        assert doc.source_type == SourceType.PDF
        assert doc.chunk_count == 5
        assert doc.filename == "test.pdf"
        assert isinstance(doc.created_at, datetime)

    def test_document_validation_empty_content(self):
        """Test validation fails with empty content"""
        doc = Document.create(
            content="",
            source_type=SourceType.PDF,
            chunk_count=1,
        )

        with pytest.raises(ValueError, match="content cannot be empty"):
            doc.validate()

    def test_document_validation_zero_chunks(self):
        """Test validation fails with zero chunks"""
        doc = Document.create(
            content="Test",
            source_type=SourceType.PDF,
            chunk_count=0,
        )

        with pytest.raises(ValueError, match="at least one chunk"):
            doc.validate()

    def test_document_display_name_with_filename(self):
        """Test display name when filename exists"""
        doc = Document.create(
            content="Test",
            source_type=SourceType.PDF,
            chunk_count=1,
            filename="my_document.pdf",
        )

        assert doc.get_display_name() == "my_document.pdf"

    def test_document_display_name_without_filename(self):
        """Test display name when filename is None"""
        doc = Document.create(
            content="Test",
            source_type=SourceType.CLIPBOARD,
            chunk_count=1,
        )

        display_name = doc.get_display_name()
        assert "Clipboard" in display_name
        assert doc.id[:8] in display_name

    def test_document_serialization(self):
        """Test to_dict and from_dict"""
        doc = Document.create(
            content="Test content",
            source_type=SourceType.TEXT_FILE,
            chunk_count=3,
            filename="test.txt",
        )

        # Serialize
        doc_dict = doc.to_dict()

        # Deserialize
        doc2 = Document.from_dict(doc_dict)

        assert doc2.id == doc.id
        assert doc2.content == doc.content
        assert doc2.source_type == doc.source_type
        assert doc2.filename == doc.filename


class TestEntity:
    """Test Entity entity"""

    def test_create_entity(self):
        """Test entity creation"""
        entity = Entity.create(
            name="Python",
            entity_type=EntityType.TECHNOLOGY,
            description="Programming language",
            source_document_id="doc123",
            confidence_score=0.95,
        )

        assert entity.id is not None
        assert entity.name == "Python"
        assert entity.entity_type == EntityType.TECHNOLOGY
        assert entity.description == "Programming language"
        assert "doc123" in entity.source_document_ids
        assert entity.confidence_score == 0.95

    def test_entity_validation_empty_name(self):
        """Test validation fails with empty name"""
        entity = Entity.create(
            name="",
            entity_type=EntityType.CONCEPT,
            description="Test",
            source_document_id="doc123",
        )

        with pytest.raises(ValueError, match="name cannot be empty"):
            entity.validate()

    def test_entity_validation_invalid_confidence(self):
        """Test validation fails with invalid confidence score"""
        entity = Entity.create(
            name="Test",
            entity_type=EntityType.CONCEPT,
            description="Test",
            source_document_id="doc123",
            confidence_score=1.5,  # Invalid: > 1.0
        )

        with pytest.raises(ValueError, match="between 0 and 1"):
            entity.validate()

    def test_entity_merge_same_name(self):
        """Test merging two entities with same name"""
        entity1 = Entity.create(
            name="Python",
            entity_type=EntityType.TECHNOLOGY,
            description="Language",
            source_document_id="doc1",
            confidence_score=0.8,
        )

        entity2 = Entity.create(
            name="Python",
            entity_type=EntityType.TECHNOLOGY,
            description="Programming language",
            source_document_id="doc2",
            confidence_score=0.9,
        )

        merged = entity1.merge_with(entity2)

        # Should keep higher confidence
        assert merged.confidence_score == 0.9

        # Should combine sources
        assert "doc1" in merged.source_document_ids
        assert "doc2" in merged.source_document_ids
        assert len(merged.source_document_ids) == 2

        # Should keep original ID
        assert merged.id == entity1.id

    def test_entity_merge_different_names_fails(self):
        """Test merging entities with different names fails"""
        entity1 = Entity.create(
            name="Python",
            entity_type=EntityType.TECHNOLOGY,
            description="Language",
            source_document_id="doc1",
        )

        entity2 = Entity.create(
            name="Java",
            entity_type=EntityType.TECHNOLOGY,
            description="Language",
            source_document_id="doc2",
        )

        with pytest.raises(ValueError, match="different names"):
            entity1.merge_with(entity2)

    def test_entity_add_source(self):
        """Test adding source document"""
        entity = Entity.create(
            name="Test",
            entity_type=EntityType.CONCEPT,
            description="Test",
            source_document_id="doc1",
        )

        entity.add_source("doc2")
        assert len(entity.source_document_ids) == 2
        assert "doc2" in entity.source_document_ids

        # Adding same source again should not duplicate
        entity.add_source("doc2")
        assert len(entity.source_document_ids) == 2


class TestChunk:
    """Test Chunk entity"""

    def test_create_chunk(self):
        """Test chunk creation"""
        chunk = Chunk.create(
            content="This is a test chunk",
            chunk_index=0,
            parent_document_id="doc123",
        )

        assert chunk.id is not None
        assert chunk.content == "This is a test chunk"
        assert chunk.chunk_index == 0
        assert chunk.parent_document_id == "doc123"
        assert chunk.token_count > 0  # Should estimate tokens
        assert chunk.embedding == []  # No embedding initially

    def test_chunk_token_estimation(self):
        """Test token count estimation"""
        # "hello world" = 2 words * 1.3 = 2.6 ≈ 2 tokens
        chunk = Chunk.create(
            content="hello world",
            chunk_index=0,
            parent_document_id="doc123",
        )

        assert chunk.token_count == 2

    def test_chunk_validation_empty_content(self):
        """Test validation fails with empty content"""
        chunk = Chunk.create(
            content="",
            chunk_index=0,
            parent_document_id="doc123",
        )

        with pytest.raises(ValueError, match="content cannot be empty"):
            chunk.validate()

    def test_chunk_validation_negative_index(self):
        """Test validation fails with negative index"""
        chunk = Chunk.create(
            content="Test",
            chunk_index=-1,
            parent_document_id="doc123",
        )

        with pytest.raises(ValueError, match="index must be >= 0"):
            chunk.validate()

    def test_chunk_has_embedding(self):
        """Test has_embedding method"""
        chunk = Chunk.create(
            content="Test",
            chunk_index=0,
            parent_document_id="doc123",
            embedding=[0.1, 0.2, 0.3],
        )

        assert chunk.has_embedding() is True

        chunk.embedding = []
        assert chunk.has_embedding() is False


class TestChatSession:
    """Test ChatSession entity"""

    def test_create_session(self):
        """Test chat session creation"""
        session = ChatSession.create(title="Test Chat")

        assert session.id is not None
        assert session.title == "Test Chat"
        assert len(session.messages) == 0
        assert isinstance(session.created_at, datetime)
        assert isinstance(session.updated_at, datetime)

    def test_create_session_auto_title(self):
        """Test auto-generated title"""
        session = ChatSession.create()

        assert "Chat" in session.title

    def test_add_message(self):
        """Test adding messages to session"""
        session = ChatSession.create()

        msg1 = Message.user_message("Hello")
        session.add_message(msg1)

        assert len(session.messages) == 1
        assert session.messages[0].content == "Hello"

        msg2 = Message.assistant_message("Hi there!")
        session.add_message(msg2)

        assert len(session.messages) == 2

    def test_get_recent_messages(self):
        """Test getting recent messages"""
        session = ChatSession.create()

        # Add 15 messages
        for i in range(15):
            session.add_message(Message.user_message(f"Message {i}"))

        recent = session.get_recent_messages(limit=10)

        assert len(recent) == 10
        # Should get last 10 messages (5-14)
        assert recent[-1].content == "Message 14"

    def test_get_messages_by_role(self):
        """Test filtering messages by role"""
        session = ChatSession.create()

        session.add_message(Message.user_message("Q1"))
        session.add_message(Message.assistant_message("A1"))
        session.add_message(Message.user_message("Q2"))
        session.add_message(Message.assistant_message("A2"))

        user_msgs = session.get_messages_by_role(MessageRole.USER)
        assert len(user_msgs) == 2

        assistant_msgs = session.get_messages_by_role(MessageRole.ASSISTANT)
        assert len(assistant_msgs) == 2

    def test_clear_history(self):
        """Test clearing chat history"""
        session = ChatSession.create()

        session.add_message(Message.user_message("Test"))
        assert len(session.messages) == 1

        session.clear_history()
        assert len(session.messages) == 0

    def test_message_count(self):
        """Test message counting"""
        session = ChatSession.create()

        assert session.message_count() == 0

        session.add_message(Message.user_message("Q1"))
        session.add_message(Message.assistant_message("A1"))

        assert session.message_count() == 2
        assert session.user_message_count() == 1
        assert session.assistant_message_count() == 1


class TestMessage:
    """Test Message entity"""

    def test_create_user_message(self):
        """Test user message creation"""
        msg = Message.user_message("Hello, world!")

        assert msg.id is not None
        assert msg.role == MessageRole.USER
        assert msg.content == "Hello, world!"
        assert isinstance(msg.timestamp, datetime)
        assert len(msg.source_ids) == 0

    def test_create_assistant_message(self):
        """Test assistant message creation"""
        msg = Message.assistant_message(
            content="Here's the answer",
            source_ids=["chunk1", "chunk2"],
        )

        assert msg.role == MessageRole.ASSISTANT
        assert msg.content == "Here's the answer"
        assert len(msg.source_ids) == 2
        assert msg.has_sources() is True

    def test_message_validation_empty_content(self):
        """Test validation fails with empty content"""
        msg = Message.create(
            role=MessageRole.USER,
            content="",
        )

        with pytest.raises(ValueError, match="content cannot be empty"):
            msg.validate()

    def test_message_serialization(self):
        """Test message serialization"""
        msg = Message.user_message("Test message")

        msg_dict = msg.to_dict()
        msg2 = Message.from_dict(msg_dict)

        assert msg2.id == msg.id
        assert msg2.role == msg.role
        assert msg2.content == msg.content
