"""
Entity Entity (Graph Node)

Represents an entity extracted from documents (e.g., "Python", "Machine Learning").
These become nodes in the knowledge graph.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
import uuid

from ..enums import EntityType


@dataclass
class Entity:
    """
    Entity extracted from documents and stored in the knowledge graph.

    Examples: "Python" (TECHNOLOGY), "Guido van Rossum" (PERSON),
    "Machine Learning" (CONCEPT)

    Attributes:
        id: Unique identifier
        name: Entity name (e.g., "Python")
        entity_type: Type of entity (PERSON, CONCEPT, etc.)
        description: Brief description of the entity
        embedding: Optional vector embedding for semantic search
        source_document_ids: List of document IDs where this entity was found
        confidence_score: Confidence of entity extraction (0.0 to 1.0)
        metadata: Additional metadata
    """

    id: str
    name: str
    entity_type: EntityType
    description: str
    source_document_ids: List[str]
    confidence_score: float
    embedding: Optional[List[float]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        name: str,
        entity_type: EntityType,
        description: str,
        source_document_id: str,
        confidence_score: float = 1.0,
        embedding: Optional[List[float]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> "Entity":
        """
        Factory method to create a new entity.

        Args:
            name: Entity name
            entity_type: Type of entity
            description: Description
            source_document_id: ID of source document
            confidence_score: Extraction confidence (default 1.0)
            embedding: Optional vector embedding
            metadata: Optional metadata

        Returns:
            New Entity instance
        """
        return cls(
            id=str(uuid.uuid4()),
            name=name,
            entity_type=entity_type,
            description=description,
            source_document_ids=[source_document_id],
            confidence_score=confidence_score,
            embedding=embedding,
            metadata=metadata or {},
        )

    def merge_with(self, other: "Entity") -> "Entity":
        """
        Merge two entities with the same name.

        When processing multiple documents, we might extract the same entity
        (e.g., "Python") multiple times. This method combines them into one.

        Args:
            other: Another entity with the same name

        Returns:
            New merged entity

        Raises:
            ValueError: If entities have different names
        """
        if self.name != other.name:
            raise ValueError(
                f"Cannot merge entities with different names: "
                f"{self.name} vs {other.name}"
            )

        # Combine source document IDs (unique)
        merged_sources = list(set(
            self.source_document_ids + other.source_document_ids
        ))

        # Use higher confidence score
        merged_confidence = max(self.confidence_score, other.confidence_score)

        # Prefer non-empty description
        merged_description = self.description or other.description

        # Prefer embedding if one exists
        merged_embedding = self.embedding or other.embedding

        # Merge metadata
        merged_metadata = {**self.metadata, **other.metadata}

        return Entity(
            id=self.id,  # Keep original ID
            name=self.name,
            entity_type=self.entity_type,
            description=merged_description,
            source_document_ids=merged_sources,
            confidence_score=merged_confidence,
            embedding=merged_embedding,
            metadata=merged_metadata,
        )

    def add_source(self, document_id: str) -> None:
        """
        Add a source document ID if not already present.

        Args:
            document_id: Document ID to add
        """
        if document_id not in self.source_document_ids:
            self.source_document_ids.append(document_id)

    def validate(self) -> bool:
        """
        Validate business rules.

        Returns:
            True if valid

        Raises:
            ValueError: If validation fails
        """
        if not self.name or len(self.name.strip()) == 0:
            raise ValueError("Entity name cannot be empty")

        if not 0.0 <= self.confidence_score <= 1.0:
            raise ValueError(
                f"Confidence score must be between 0 and 1, "
                f"got {self.confidence_score}"
            )

        if self.embedding is not None:
            if len(self.embedding) != 1536:  # OpenAI embedding dimension
                raise ValueError(
                    f"Embedding dimension must be 1536, "
                    f"got {len(self.embedding)}"
                )

        return True

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "name": self.name,
            "entity_type": self.entity_type.value,
            "description": self.description,
            "source_document_ids": self.source_document_ids,
            "confidence_score": self.confidence_score,
            "embedding": self.embedding,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Entity":
        """Create Entity from dictionary"""
        return cls(
            id=data["id"],
            name=data["name"],
            entity_type=EntityType(data["entity_type"]),
            description=data["description"],
            source_document_ids=data["source_document_ids"],
            confidence_score=data["confidence_score"],
            embedding=data.get("embedding"),
            metadata=data.get("metadata", {}),
        )

    def __repr__(self) -> str:
        """String representation"""
        return (
            f"Entity(name={self.name}, "
            f"type={self.entity_type.value}, "
            f"confidence={self.confidence_score:.2f})"
        )
