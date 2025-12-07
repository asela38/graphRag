"""
Chunk Entity

Represents a text chunk from a document. Documents are split into chunks
for processing and storage.
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import uuid


@dataclass
class Chunk:
    """
    A chunk of text from a document.

    Documents are split into chunks for:
    1. Manageable processing (LLM context limits)
    2. Granular retrieval (retrieve relevant sections, not entire docs)
    3. Better embeddings (smaller, focused text)

    Attributes:
        id: Unique identifier
        content: Text content of this chunk
        embedding: Vector embedding for semantic search
        chunk_index: Position in the original document (0-indexed)
        parent_document_id: ID of the parent document
        token_count: Approximate number of tokens
        metadata: Additional metadata (e.g., page number for PDFs)
    """

    id: str
    content: str
    embedding: List[float]
    chunk_index: int
    parent_document_id: str
    token_count: int
    metadata: Dict[str, Any]

    @classmethod
    def create(
        cls,
        content: str,
        chunk_index: int,
        parent_document_id: str,
        embedding: Optional[List[float]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> "Chunk":
        """
        Factory method to create a new chunk.

        Args:
            content: Chunk text
            chunk_index: Position in document
            parent_document_id: Parent document ID
            embedding: Optional embedding (can be added later)
            metadata: Optional metadata

        Returns:
            New Chunk instance
        """
        # Simple token count estimation (words * 1.3)
        # More accurate token counting can be done with tiktoken
        token_count = cls._estimate_token_count(content)

        return cls(
            id=str(uuid.uuid4()),
            content=content,
            embedding=embedding or [],
            chunk_index=chunk_index,
            parent_document_id=parent_document_id,
            token_count=token_count,
            metadata=metadata or {},
        )

    @staticmethod
    def _estimate_token_count(text: str) -> int:
        """
        Estimate token count for text.

        Simple estimation: word count * 1.3
        For more accuracy, use tiktoken library.

        Args:
            text: Text to count tokens for

        Returns:
            Estimated token count
        """
        word_count = len(text.split())
        return int(word_count * 1.3)

    def calculate_token_count(self) -> int:
        """
        Calculate and update token count.

        Returns:
            Token count
        """
        self.token_count = self._estimate_token_count(self.content)
        return self.token_count

    def has_embedding(self) -> bool:
        """Check if chunk has an embedding"""
        return self.embedding is not None and len(self.embedding) > 0

    def validate(self) -> bool:
        """
        Validate business rules.

        Returns:
            True if valid

        Raises:
            ValueError: If validation fails
        """
        if not self.content or len(self.content.strip()) == 0:
            raise ValueError("Chunk content cannot be empty")

        if self.chunk_index < 0:
            raise ValueError(f"Chunk index must be >= 0, got {self.chunk_index}")

        if self.has_embedding():
            if len(self.embedding) != 1536:
                raise ValueError(
                    f"Embedding dimension must be 1536, "
                    f"got {len(self.embedding)}"
                )

        return True

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "content": self.content,
            "embedding": self.embedding,
            "chunk_index": self.chunk_index,
            "parent_document_id": self.parent_document_id,
            "token_count": self.token_count,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Chunk":
        """Create Chunk from dictionary"""
        return cls(
            id=data["id"],
            content=data["content"],
            embedding=data.get("embedding", []),
            chunk_index=data["chunk_index"],
            parent_document_id=data["parent_document_id"],
            token_count=data["token_count"],
            metadata=data.get("metadata", {}),
        )

    def __repr__(self) -> str:
        """String representation"""
        preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return (
            f"Chunk(index={self.chunk_index}, "
            f"tokens={self.token_count}, "
            f"preview='{preview}')"
        )
