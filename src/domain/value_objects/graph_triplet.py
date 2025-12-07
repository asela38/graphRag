"""
Graph Triplet Value Object

Represents a (subject, predicate, object) triplet extracted from text.
This is the fundamental building block of the knowledge graph.
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional

from ..enums import RelationType


@dataclass(frozen=True)
class GraphTriplet:
    """
    Immutable triplet representing a knowledge graph relationship.

    A triplet consists of:
    - Subject: The source entity (e.g., "Python")
    - Predicate: The relationship type (e.g., USED_FOR)
    - Object: The target entity (e.g., "Web Development")

    Example:
        ("Python", USED_FOR, "Web Development")
        ("React", DEPENDS_ON, "JavaScript")
        ("Einstein", CREATED_BY, "Theory of Relativity")

    This is a value object in DDD terms - it has no identity and is
    immutable. Two triplets with the same values are considered equal.

    Attributes:
        subject: Subject entity name
        predicate: Relationship type
        object: Object entity name
        confidence_score: Confidence of extraction (0.0 to 1.0)
        source_chunk_id: ID of chunk where this was extracted
        metadata: Additional metadata (e.g., context, evidence text)
    """

    subject: str
    predicate: RelationType
    object: str
    confidence_score: float
    source_chunk_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        """Validate triplet on creation"""
        if not self.subject or len(self.subject.strip()) == 0:
            raise ValueError("Subject cannot be empty")

        if not self.object or len(self.object.strip()) == 0:
            raise ValueError("Object cannot be empty")

        if not 0.0 <= self.confidence_score <= 1.0:
            raise ValueError(
                f"Confidence score must be between 0 and 1, "
                f"got {self.confidence_score}"
            )

    def to_tuple(self) -> tuple:
        """
        Convert to simple tuple format.

        Returns:
            (subject, predicate, object) tuple
        """
        return (self.subject, self.predicate.value, self.object)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "subject": self.subject,
            "predicate": self.predicate.value,
            "object": self.object,
            "confidence_score": self.confidence_score,
            "source_chunk_id": self.source_chunk_id,
            "metadata": self.metadata or {},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GraphTriplet":
        """Create GraphTriplet from dictionary"""
        return cls(
            subject=data["subject"],
            predicate=RelationType(data["predicate"]),
            object=data["object"],
            confidence_score=data["confidence_score"],
            source_chunk_id=data.get("source_chunk_id"),
            metadata=data.get("metadata"),
        )

    def reverse(self) -> "GraphTriplet":
        """
        Create a reversed triplet (swap subject and object).

        Useful for bidirectional relationships.

        Returns:
            New GraphTriplet with reversed direction
        """
        # Map predicates to their reverses
        reverse_predicates = {
            RelationType.USES: RelationType.USED_FOR,
            RelationType.USED_FOR: RelationType.USES,
            RelationType.PART_OF: RelationType.PART_OF,  # Symmetric
            RelationType.CREATED_BY: RelationType.CREATED_BY,  # Needs context
            # Add more mappings as needed
        }

        reversed_predicate = reverse_predicates.get(self.predicate, self.predicate)

        return GraphTriplet(
            subject=self.object,
            predicate=reversed_predicate,
            object=self.subject,
            confidence_score=self.confidence_score,
            source_chunk_id=self.source_chunk_id,
            metadata=self.metadata,
        )

    def __repr__(self) -> str:
        """String representation"""
        return (
            f"GraphTriplet("
            f"'{self.subject}' --[{self.predicate.value}]--> '{self.object}', "
            f"confidence={self.confidence_score:.2f})"
        )
