"""
Retrieval Context Value Object

Represents the context retrieved for answering a query.
Includes chunks, entities, relationships, and metadata about retrieval.
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional

from ..enums import RetrievalMethod


@dataclass(frozen=True)
class RetrievalContext:
    """
    Immutable context retrieved for a user query.

    When a user asks a question, the system retrieves relevant:
    - Text chunks (from vector/keyword search)
    - Entities (from graph traversal)
    - Relationships (from graph traversal)

    This value object packages all retrieved context together with
    metadata about how it was retrieved.

    Attributes:
        chunk_ids: IDs of relevant chunks
        entity_ids: IDs of relevant entities
        relationship_data: Relationship information (triplets)
        retrieval_method: How context was retrieved
        relevance_scores: Scores for each retrieved item
        query: Original user query
        metadata: Additional metadata
    """

    chunk_ids: List[str]
    entity_ids: List[str]
    relationship_data: List[Dict[str, Any]]
    retrieval_method: RetrievalMethod
    relevance_scores: Dict[str, float]
    query: str
    metadata: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        """Validate retrieval context on creation"""
        if not self.query or len(self.query.strip()) == 0:
            raise ValueError("Query cannot be empty")

        # Validate relevance scores are between 0 and 1
        for item_id, score in self.relevance_scores.items():
            if not 0.0 <= score <= 1.0:
                raise ValueError(
                    f"Relevance score for {item_id} must be between 0 and 1, "
                    f"got {score}"
                )

    @classmethod
    def create(
        cls,
        query: str,
        retrieval_method: RetrievalMethod,
        chunk_ids: Optional[List[str]] = None,
        entity_ids: Optional[List[str]] = None,
        relationship_data: Optional[List[Dict[str, Any]]] = None,
        relevance_scores: Optional[Dict[str, float]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> "RetrievalContext":
        """
        Factory method to create retrieval context.

        Args:
            query: User query
            retrieval_method: How context was retrieved
            chunk_ids: Optional chunk IDs
            entity_ids: Optional entity IDs
            relationship_data: Optional relationship data
            relevance_scores: Optional relevance scores
            metadata: Optional metadata

        Returns:
            New RetrievalContext instance
        """
        return cls(
            chunk_ids=chunk_ids or [],
            entity_ids=entity_ids or [],
            relationship_data=relationship_data or [],
            retrieval_method=retrieval_method,
            relevance_scores=relevance_scores or {},
            query=query,
            metadata=metadata,
        )

    def has_chunks(self) -> bool:
        """Check if context has chunks"""
        return len(self.chunk_ids) > 0

    def has_entities(self) -> bool:
        """Check if context has entities"""
        return len(self.entity_ids) > 0

    def has_relationships(self) -> bool:
        """Check if context has relationships"""
        return len(self.relationship_data) > 0

    def is_empty(self) -> bool:
        """Check if context is empty (no retrieved items)"""
        return not (self.has_chunks() or self.has_entities() or self.has_relationships())

    def chunk_count(self) -> int:
        """Get number of chunks"""
        return len(self.chunk_ids)

    def entity_count(self) -> int:
        """Get number of entities"""
        return len(self.entity_ids)

    def relationship_count(self) -> int:
        """Get number of relationships"""
        return len(self.relationship_data)

    def total_items(self) -> int:
        """Get total number of retrieved items"""
        return self.chunk_count() + self.entity_count() + self.relationship_count()

    def get_top_chunks(self, limit: int = 5) -> List[str]:
        """
        Get top N chunks by relevance score.

        Args:
            limit: Maximum number of chunks

        Returns:
            List of top chunk IDs
        """
        # Sort chunks by relevance score (descending)
        sorted_chunks = sorted(
            [(cid, self.relevance_scores.get(cid, 0.0)) for cid in self.chunk_ids],
            key=lambda x: x[1],
            reverse=True,
        )

        return [cid for cid, _ in sorted_chunks[:limit]]

    def get_top_entities(self, limit: int = 5) -> List[str]:
        """
        Get top N entities by relevance score.

        Args:
            limit: Maximum number of entities

        Returns:
            List of top entity IDs
        """
        # Sort entities by relevance score (descending)
        sorted_entities = sorted(
            [(eid, self.relevance_scores.get(eid, 0.0)) for eid in self.entity_ids],
            key=lambda x: x[1],
            reverse=True,
        )

        return [eid for eid, _ in sorted_entities[:limit]]

    def get_average_relevance(self) -> float:
        """
        Calculate average relevance score across all items.

        Returns:
            Average relevance score, or 0.0 if no items
        """
        if not self.relevance_scores:
            return 0.0

        return sum(self.relevance_scores.values()) / len(self.relevance_scores)

    def merge_with(self, other: "RetrievalContext") -> "RetrievalContext":
        """
        Merge this context with another (for hybrid retrieval).

        Combines chunks, entities, relationships from both contexts.
        Uses Reciprocal Rank Fusion (RRF) for merging relevance scores.

        Args:
            other: Another RetrievalContext

        Returns:
            New merged RetrievalContext
        """
        # Combine IDs (unique)
        merged_chunk_ids = list(set(self.chunk_ids + other.chunk_ids))
        merged_entity_ids = list(set(self.entity_ids + other.entity_ids))
        merged_relationship_data = self.relationship_data + other.relationship_data

        # Merge relevance scores using RRF
        merged_scores = {}

        # Add scores from both contexts
        for item_id in set(list(self.relevance_scores.keys()) + list(other.relevance_scores.keys())):
            score1 = self.relevance_scores.get(item_id, 0.0)
            score2 = other.relevance_scores.get(item_id, 0.0)

            # Simple averaging (can be replaced with RRF)
            merged_scores[item_id] = (score1 + score2) / 2.0

        # Determine method (hybrid if different methods)
        merged_method = (
            RetrievalMethod.HYBRID
            if self.retrieval_method != other.retrieval_method
            else self.retrieval_method
        )

        # Merge metadata
        merged_metadata = {**(self.metadata or {}), **(other.metadata or {})}

        return RetrievalContext(
            chunk_ids=merged_chunk_ids,
            entity_ids=merged_entity_ids,
            relationship_data=merged_relationship_data,
            retrieval_method=merged_method,
            relevance_scores=merged_scores,
            query=self.query,  # Keep original query
            metadata=merged_metadata,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "chunk_ids": self.chunk_ids,
            "entity_ids": self.entity_ids,
            "relationship_data": self.relationship_data,
            "retrieval_method": self.retrieval_method.value,
            "relevance_scores": self.relevance_scores,
            "query": self.query,
            "metadata": self.metadata or {},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RetrievalContext":
        """Create RetrievalContext from dictionary"""
        return cls(
            chunk_ids=data["chunk_ids"],
            entity_ids=data["entity_ids"],
            relationship_data=data["relationship_data"],
            retrieval_method=RetrievalMethod(data["retrieval_method"]),
            relevance_scores=data["relevance_scores"],
            query=data["query"],
            metadata=data.get("metadata"),
        )

    def __repr__(self) -> str:
        """String representation"""
        return (
            f"RetrievalContext("
            f"chunks={self.chunk_count()}, "
            f"entities={self.entity_count()}, "
            f"relationships={self.relationship_count()}, "
            f"method={self.retrieval_method.value}, "
            f"avg_relevance={self.get_average_relevance():.2f})"
        )
