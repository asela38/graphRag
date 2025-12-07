"""
Relationship Value Object

Represents a relationship between two entities in the knowledge graph.
More detailed than GraphTriplet, includes strength, evidence, and metadata.
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional, List

from ..enums import RelationType


@dataclass(frozen=True)
class Relationship:
    """
    Immutable relationship between two entities.

    While GraphTriplet represents the basic (subject, predicate, object)
    structure, Relationship adds additional context like strength,
    evidence text, and source tracking.

    This is used in the graph database and for reasoning.

    Attributes:
        source_entity_id: ID of source entity
        target_entity_id: ID of target entity
        relation_type: Type of relationship
        strength: Relationship strength/weight (0.0 to 1.0)
        evidence_text: Text snippet that evidences this relationship
        source_chunk_ids: IDs of chunks supporting this relationship
        bidirectional: Whether relationship is bidirectional
        metadata: Additional metadata
    """

    source_entity_id: str
    target_entity_id: str
    relation_type: RelationType
    strength: float
    evidence_text: Optional[str] = None
    source_chunk_ids: Optional[List[str]] = None
    bidirectional: bool = False
    metadata: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        """Validate relationship on creation"""
        if not self.source_entity_id or len(self.source_entity_id.strip()) == 0:
            raise ValueError("Source entity ID cannot be empty")

        if not self.target_entity_id or len(self.target_entity_id.strip()) == 0:
            raise ValueError("Target entity ID cannot be empty")

        if self.source_entity_id == self.target_entity_id:
            raise ValueError("Cannot create relationship from entity to itself")

        if not 0.0 <= self.strength <= 1.0:
            raise ValueError(
                f"Relationship strength must be between 0 and 1, "
                f"got {self.strength}"
            )

    def has_evidence(self) -> bool:
        """Check if relationship has evidence text"""
        return self.evidence_text is not None and len(self.evidence_text) > 0

    def has_sources(self) -> bool:
        """Check if relationship has source chunks"""
        return self.source_chunk_ids is not None and len(self.source_chunk_ids) > 0

    def is_strong(self, threshold: float = 0.7) -> bool:
        """
        Check if relationship is strong.

        Args:
            threshold: Strength threshold (default 0.7)

        Returns:
            True if strength >= threshold
        """
        return self.strength >= threshold

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "source_entity_id": self.source_entity_id,
            "target_entity_id": self.target_entity_id,
            "relation_type": self.relation_type.value,
            "strength": self.strength,
            "evidence_text": self.evidence_text,
            "source_chunk_ids": self.source_chunk_ids or [],
            "bidirectional": self.bidirectional,
            "metadata": self.metadata or {},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Relationship":
        """Create Relationship from dictionary"""
        return cls(
            source_entity_id=data["source_entity_id"],
            target_entity_id=data["target_entity_id"],
            relation_type=RelationType(data["relation_type"]),
            strength=data["strength"],
            evidence_text=data.get("evidence_text"),
            source_chunk_ids=data.get("source_chunk_ids"),
            bidirectional=data.get("bidirectional", False),
            metadata=data.get("metadata"),
        )

    @classmethod
    def from_triplet(
        cls,
        triplet: "GraphTriplet",
        source_entity_id: str,
        target_entity_id: str,
        evidence_text: Optional[str] = None,
    ) -> "Relationship":
        """
        Create Relationship from GraphTriplet.

        Args:
            triplet: GraphTriplet to convert
            source_entity_id: ID of source entity
            target_entity_id: ID of target entity
            evidence_text: Optional evidence text

        Returns:
            New Relationship instance
        """
        from .graph_triplet import GraphTriplet

        return cls(
            source_entity_id=source_entity_id,
            target_entity_id=target_entity_id,
            relation_type=triplet.predicate,
            strength=triplet.confidence_score,
            evidence_text=evidence_text,
            source_chunk_ids=[triplet.source_chunk_id] if triplet.source_chunk_id else None,
            metadata=triplet.metadata,
        )

    def reverse(self) -> "Relationship":
        """
        Create a reversed relationship (swap source and target).

        Returns:
            New Relationship with reversed direction
        """
        # Map predicates to their reverses
        reverse_predicates = {
            RelationType.USES: RelationType.USED_FOR,
            RelationType.USED_FOR: RelationType.USES,
            RelationType.PART_OF: RelationType.PART_OF,
            RelationType.DEPENDS_ON: RelationType.DEPENDS_ON,
            # Add more as needed
        }

        reversed_type = reverse_predicates.get(self.relation_type, self.relation_type)

        return Relationship(
            source_entity_id=self.target_entity_id,
            target_entity_id=self.source_entity_id,
            relation_type=reversed_type,
            strength=self.strength,
            evidence_text=self.evidence_text,
            source_chunk_ids=self.source_chunk_ids,
            bidirectional=self.bidirectional,
            metadata=self.metadata,
        )

    def __repr__(self) -> str:
        """String representation"""
        arrow = "<-->" if self.bidirectional else "-->"
        return (
            f"Relationship("
            f"{self.source_entity_id[:8]}... {arrow} {self.target_entity_id[:8]}..., "
            f"type={self.relation_type.value}, "
            f"strength={self.strength:.2f})"
        )
