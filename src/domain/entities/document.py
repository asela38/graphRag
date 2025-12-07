"""
Document Entity

Represents a document uploaded to the system. This is a core domain entity
that contains the source content and metadata.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any
import uuid

from ..enums import SourceType


@dataclass
class Document:
    """
    Document entity representing an uploaded document.

    This is a domain entity (not a value object) because it has identity
    (id) and its state can change over time. Two documents with the same
    content but different IDs are different documents.

    Attributes:
        id: Unique identifier for the document
        filename: Original filename (if from file upload)
        content: Full text content of the document
        source_type: How the document was added (PDF, text file, etc.)
        chunk_count: Number of chunks this document was split into
        created_at: When the document was added to the system
        metadata: Additional metadata (flexible for future extensions)
    """

    id: str
    content: str
    source_type: SourceType
    chunk_count: int
    created_at: datetime
    filename: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        content: str,
        source_type: SourceType,
        chunk_count: int,
        filename: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> "Document":
        """
        Factory method to create a new document with generated ID.

        Args:
            content: Document text content
            source_type: How the document was added
            chunk_count: Number of chunks
            filename: Optional filename
            metadata: Optional metadata dictionary

        Returns:
            New Document instance
        """
        return cls(
            id=str(uuid.uuid4()),
            content=content,
            source_type=source_type,
            chunk_count=chunk_count,
            filename=filename,
            created_at=datetime.now(),
            metadata=metadata or {},
        )

    def get_display_name(self) -> str:
        """
        Get a human-readable name for this document.

        Returns:
            Filename if available, otherwise a truncated ID with description
        """
        if self.filename:
            return self.filename

        # For pasted text or other sources without filenames
        source_label = self.source_type.value.replace("_", " ").title()
        return f"{source_label} ({self.id[:8]}...)"

    def validate(self) -> bool:
        """
        Validate business rules for this document.

        Returns:
            True if valid

        Raises:
            ValueError: If validation fails
        """
        if not self.content or len(self.content.strip()) == 0:
            raise ValueError("Document content cannot be empty")

        if self.chunk_count < 1:
            raise ValueError("Document must have at least one chunk")

        if len(self.content) > 10_000_000:  # 10MB text limit
            raise ValueError("Document content exceeds maximum size (10MB)")

        return True

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary representation.

        Returns:
            Dictionary with all document fields
        """
        return {
            "id": self.id,
            "filename": self.filename,
            "content": self.content,
            "source_type": self.source_type.value,
            "chunk_count": self.chunk_count,
            "created_at": self.created_at.isoformat(),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Document":
        """
        Create Document from dictionary.

        Args:
            data: Dictionary with document fields

        Returns:
            Document instance
        """
        return cls(
            id=data["id"],
            filename=data.get("filename"),
            content=data["content"],
            source_type=SourceType(data["source_type"]),
            chunk_count=data["chunk_count"],
            created_at=datetime.fromisoformat(data["created_at"]),
            metadata=data.get("metadata", {}),
        )

    def __repr__(self) -> str:
        """String representation for debugging"""
        return (
            f"Document(id={self.id[:8]}..., "
            f"name={self.get_display_name()}, "
            f"chunks={self.chunk_count})"
        )
