"""
Graph Repository Interface

Defines the contract for graph database operations.
Implementations will use Neo4j or other graph databases.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

from ..entities import Entity, Chunk
from ..value_objects import GraphTriplet, Relationship, VectorEmbedding, RetrievalContext
from ..enums import RelationType


class IGraphRepository(ABC):
    """
    Interface for graph database operations.

    This is a domain-layer interface following the Dependency Inversion
    Principle. The domain layer defines what operations it needs, and
    the infrastructure layer provides the implementation.

    Responsibilities:
    - Store/retrieve entities and relationships
    - Vector search for semantic similarity
    - Graph traversal for multi-hop reasoning
    - Hybrid retrieval (vector + graph + keyword)
    """

    @abstractmethod
    async def save_entity(self, entity: Entity) -> None:
        """
        Save an entity to the graph.

        If entity already exists (by name), it should be merged.

        Args:
            entity: Entity to save
        """
        pass

    @abstractmethod
    async def save_entities(self, entities: List[Entity]) -> None:
        """
        Save multiple entities in batch.

        Args:
            entities: List of entities to save
        """
        pass

    @abstractmethod
    async def get_entity_by_id(self, entity_id: str) -> Optional[Entity]:
        """
        Retrieve an entity by ID.

        Args:
            entity_id: Entity ID

        Returns:
            Entity if found, None otherwise
        """
        pass

    @abstractmethod
    async def get_entity_by_name(self, name: str) -> Optional[Entity]:
        """
        Retrieve an entity by name.

        Args:
            name: Entity name

        Returns:
            Entity if found, None otherwise
        """
        pass

    @abstractmethod
    async def save_chunk(self, chunk: Chunk) -> None:
        """
        Save a chunk to the graph.

        Args:
            chunk: Chunk to save
        """
        pass

    @abstractmethod
    async def save_chunks(self, chunks: List[Chunk]) -> None:
        """
        Save multiple chunks in batch.

        Args:
            chunks: List of chunks to save
        """
        pass

    @abstractmethod
    async def get_chunk_by_id(self, chunk_id: str) -> Optional[Chunk]:
        """
        Retrieve a chunk by ID.

        Args:
            chunk_id: Chunk ID

        Returns:
            Chunk if found, None otherwise
        """
        pass

    @abstractmethod
    async def create_relationship(self, relationship: Relationship) -> None:
        """
        Create a relationship between two entities.

        Args:
            relationship: Relationship to create
        """
        pass

    @abstractmethod
    async def create_relationships(self, relationships: List[Relationship]) -> None:
        """
        Create multiple relationships in batch.

        Args:
            relationships: List of relationships to create
        """
        pass

    @abstractmethod
    async def get_related_entities(
        self,
        entity_id: str,
        relation_type: Optional[RelationType] = None,
        max_depth: int = 1,
    ) -> List[Entity]:
        """
        Get entities related to a given entity.

        Performs graph traversal up to max_depth hops.

        Args:
            entity_id: Source entity ID
            relation_type: Optional filter by relationship type
            max_depth: Maximum traversal depth (default 1)

        Returns:
            List of related entities
        """
        pass

    @abstractmethod
    async def vector_search(
        self,
        query_embedding: VectorEmbedding,
        limit: int = 5,
        similarity_threshold: float = 0.7,
    ) -> List[Chunk]:
        """
        Perform vector similarity search.

        Args:
            query_embedding: Query vector embedding
            limit: Maximum number of results
            similarity_threshold: Minimum similarity score

        Returns:
            List of similar chunks
        """
        pass

    @abstractmethod
    async def keyword_search(
        self,
        query: str,
        limit: int = 5,
    ) -> List[Chunk]:
        """
        Perform keyword/full-text search.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of matching chunks
        """
        pass

    @abstractmethod
    async def hybrid_search(
        self,
        query: str,
        query_embedding: VectorEmbedding,
        limit: int = 5,
    ) -> RetrievalContext:
        """
        Perform hybrid search (vector + keyword + graph).

        This is the main retrieval method for GraphRAG.

        Steps:
        1. Vector search for semantic similarity
        2. Keyword search for exact matches
        3. Extract entities from top results
        4. Graph traversal to find related entities
        5. Merge results using Reciprocal Rank Fusion

        Args:
            query: User query text
            query_embedding: Query vector embedding
            limit: Maximum number of results

        Returns:
            RetrievalContext with chunks, entities, relationships
        """
        pass

    @abstractmethod
    async def get_entity_neighbors(
        self,
        entity_id: str,
        max_neighbors: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Get immediate neighbors of an entity with relationship info.

        Args:
            entity_id: Entity ID
            max_neighbors: Maximum neighbors to return

        Returns:
            List of dicts with neighbor entity and relationship info
        """
        pass

    @abstractmethod
    async def find_path_between_entities(
        self,
        source_entity_id: str,
        target_entity_id: str,
        max_depth: int = 3,
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Find shortest path between two entities.

        Useful for multi-hop reasoning.

        Args:
            source_entity_id: Source entity ID
            target_entity_id: Target entity ID
            max_depth: Maximum path length

        Returns:
            Path as list of nodes and relationships, or None if no path
        """
        pass

    @abstractmethod
    async def delete_document_data(self, document_id: str) -> None:
        """
        Delete all data associated with a document.

        This includes chunks and potentially entities (if not shared
        with other documents).

        Args:
            document_id: Document ID
        """
        pass

    @abstractmethod
    async def get_statistics(self) -> Dict[str, Any]:
        """
        Get graph statistics.

        Returns:
            Dict with stats like entity count, relationship count, etc.
        """
        pass
