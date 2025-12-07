"""
Neo4j Graph Repository Implementation

Implements IGraphRepository interface for Neo4j database operations.
"""

import logging
from typing import List, Dict, Any, Optional

from ...domain.entities import Entity, Chunk
from ...domain.value_objects import GraphTriplet, Relationship, VectorEmbedding, RetrievalContext
from ...domain.enums import RelationType, EntityType, RetrievalMethod
from ...domain.repositories import IGraphRepository
from .connection import Neo4jConnection


logger = logging.getLogger(__name__)


class Neo4jGraphRepository(IGraphRepository):
    """
    Neo4j implementation of graph repository.

    This is the Anti-Corruption Layer (ACL) that translates between
    domain entities and Neo4j's graph structure.
    """

    def __init__(self, connection: Neo4jConnection):
        """
        Initialize repository with Neo4j connection.

        Args:
            connection: Neo4jConnection instance
        """
        self.connection = connection

    async def save_entity(self, entity: Entity) -> None:
        """
        Save an entity to the graph.

        Uses MERGE to avoid duplicates - if entity with same name exists,
        it will be updated/merged.
        """
        query = """
        MERGE (e:Entity {name: $name})
        SET e.id = $id,
            e.entity_type = $entity_type,
            e.description = $description,
            e.confidence_score = $confidence_score,
            e.embedding = $embedding,
            e.metadata = $metadata,
            e.source_document_ids = $source_document_ids
        RETURN e
        """

        parameters = {
            "id": entity.id,
            "name": entity.name,
            "entity_type": entity.entity_type.value,
            "description": entity.description,
            "confidence_score": entity.confidence_score,
            "embedding": entity.embedding,
            "metadata": entity.metadata,
            "source_document_ids": entity.source_document_ids,
        }

        await self.connection.execute_write(query, parameters)
        logger.debug(f"Saved entity: {entity.name}")

    async def save_entities(self, entities: List[Entity]) -> None:
        """Save multiple entities in batch"""
        if not entities:
            return

        query = """
        UNWIND $entities AS entity
        MERGE (e:Entity {name: entity.name})
        SET e.id = entity.id,
            e.entity_type = entity.entity_type,
            e.description = entity.description,
            e.confidence_score = entity.confidence_score,
            e.embedding = entity.embedding,
            e.metadata = entity.metadata,
            e.source_document_ids = entity.source_document_ids
        """

        parameters = {
            "entities": [
                {
                    "id": e.id,
                    "name": e.name,
                    "entity_type": e.entity_type.value,
                    "description": e.description,
                    "confidence_score": e.confidence_score,
                    "embedding": e.embedding,
                    "metadata": e.metadata,
                    "source_document_ids": e.source_document_ids,
                }
                for e in entities
            ]
        }

        await self.connection.execute_write(query, parameters)
        logger.info(f"Saved {len(entities)} entities in batch")

    async def get_entity_by_id(self, entity_id: str) -> Optional[Entity]:
        """Retrieve an entity by ID"""
        query = """
        MATCH (e:Entity {id: $entity_id})
        RETURN e
        """

        results = await self.connection.execute_query(query, {"entity_id": entity_id})

        if not results:
            return None

        node = results[0]["e"]
        return self._node_to_entity(node)

    async def get_entity_by_name(self, name: str) -> Optional[Entity]:
        """Retrieve an entity by name"""
        query = """
        MATCH (e:Entity {name: $name})
        RETURN e
        """

        results = await self.connection.execute_query(query, {"name": name})

        if not results:
            return None

        node = results[0]["e"]
        return self._node_to_entity(node)

    async def save_chunk(self, chunk: Chunk) -> None:
        """Save a chunk to the graph"""
        query = """
        MERGE (c:Chunk {id: $id})
        SET c.content = $content,
            c.embedding = $embedding,
            c.chunk_index = $chunk_index,
            c.parent_document_id = $parent_document_id,
            c.token_count = $token_count
        RETURN c
        """

        parameters = {
            "id": chunk.id,
            "content": chunk.content,
            "embedding": chunk.embedding,
            "chunk_index": chunk.chunk_index,
            "parent_document_id": chunk.parent_document_id,
            "token_count": chunk.token_count,
        }

        # Add flattened metadata properties if present
        if chunk.metadata:
            for key, value in chunk.metadata.items():
                # Convert nested values to strings for Neo4j compatibility
                if isinstance(value, (dict, list)):
                    import json
                    parameters[f"metadata_{key}"] = json.dumps(value)
                else:
                    parameters[f"metadata_{key}"] = str(value)
                query = query.replace("RETURN c", f"SET c.metadata_{key} = ${f'metadata_{key}'}\nRETURN c")

        await self.connection.execute_write(query, parameters)
        logger.debug(f"Saved chunk: {chunk.id}")

    async def save_chunks(self, chunks: List[Chunk]) -> None:
        """Save multiple chunks in batch"""
        if not chunks:
            return

        import json

        # Prepare chunk data with flattened metadata
        chunk_data = []
        for c in chunks:
            data = {
                "id": c.id,
                "content": c.content,
                "embedding": c.embedding,
                "chunk_index": c.chunk_index,
                "parent_document_id": c.parent_document_id,
                "token_count": c.token_count,
            }

            # Flatten metadata into separate properties
            if c.metadata:
                for key, value in c.metadata.items():
                    if isinstance(value, (dict, list)):
                        data[f"metadata_{key}"] = json.dumps(value)
                    else:
                        data[f"metadata_{key}"] = str(value)

            chunk_data.append(data)

        # Build query with metadata properties
        metadata_props = ""
        if chunks and chunks[0].metadata:
            for key in chunks[0].metadata.keys():
                metadata_props += f",\n            c.metadata_{key} = chunk.metadata_{key}"

        query = f"""
        UNWIND $chunks AS chunk
        MERGE (c:Chunk {{id: chunk.id}})
        SET c.content = chunk.content,
            c.embedding = chunk.embedding,
            c.chunk_index = chunk.chunk_index,
            c.parent_document_id = chunk.parent_document_id,
            c.token_count = chunk.token_count{metadata_props}
        """

        parameters = {"chunks": chunk_data}

        await self.connection.execute_write(query, parameters)
        logger.info(f"Saved {len(chunks)} chunks in batch")

    async def get_chunk_by_id(self, chunk_id: str) -> Optional[Chunk]:
        """Retrieve a chunk by ID"""
        query = """
        MATCH (c:Chunk {id: $chunk_id})
        RETURN c
        """

        results = await self.connection.execute_query(query, {"chunk_id": chunk_id})

        if not results:
            return None

        node = results[0]["c"]
        return self._node_to_chunk(node)

    async def create_relationship(self, relationship: Relationship) -> None:
        """Create a relationship between two entities"""
        query = """
        MATCH (source:Entity {id: $source_id})
        MATCH (target:Entity {id: $target_id})
        MERGE (source)-[r:RELATES {type: $relation_type}]->(target)
        SET r.strength = $strength,
            r.evidence_text = $evidence_text,
            r.source_chunk_ids = $source_chunk_ids,
            r.bidirectional = $bidirectional,
            r.metadata = $metadata
        RETURN r
        """

        parameters = {
            "source_id": relationship.source_entity_id,
            "target_id": relationship.target_entity_id,
            "relation_type": relationship.relation_type.value,
            "strength": relationship.strength,
            "evidence_text": relationship.evidence_text,
            "source_chunk_ids": relationship.source_chunk_ids or [],
            "bidirectional": relationship.bidirectional,
            "metadata": relationship.metadata or {},
        }

        await self.connection.execute_write(query, parameters)
        logger.debug(f"Created relationship: {relationship}")

    async def create_relationships(self, relationships: List[Relationship]) -> None:
        """Create multiple relationships in batch"""
        if not relationships:
            return

        query = """
        UNWIND $relationships AS rel
        MATCH (source:Entity {id: rel.source_id})
        MATCH (target:Entity {id: rel.target_id})
        MERGE (source)-[r:RELATES {type: rel.relation_type}]->(target)
        SET r.strength = rel.strength,
            r.evidence_text = rel.evidence_text,
            r.source_chunk_ids = rel.source_chunk_ids,
            r.bidirectional = rel.bidirectional,
            r.metadata = rel.metadata
        """

        parameters = {
            "relationships": [
                {
                    "source_id": r.source_entity_id,
                    "target_id": r.target_entity_id,
                    "relation_type": r.relation_type.value,
                    "strength": r.strength,
                    "evidence_text": r.evidence_text,
                    "source_chunk_ids": r.source_chunk_ids or [],
                    "bidirectional": r.bidirectional,
                    "metadata": r.metadata or {},
                }
                for r in relationships
            ]
        }

        await self.connection.execute_write(query, parameters)
        logger.info(f"Created {len(relationships)} relationships in batch")

    async def get_related_entities(
        self,
        entity_id: str,
        relation_type: Optional[RelationType] = None,
        max_depth: int = 1,
    ) -> List[Entity]:
        """
        Get entities related to a given entity via graph traversal.
        """
        # Build relationship filter
        rel_filter = f"{{type: '{relation_type.value}'}}" if relation_type else ""

        query = f"""
        MATCH (start:Entity {{id: $entity_id}})-[r:RELATES{rel_filter}*1..{max_depth}]-(related:Entity)
        RETURN DISTINCT related
        """

        results = await self.connection.execute_query(query, {"entity_id": entity_id})

        entities = []
        for record in results:
            node = record["related"]
            entities.append(self._node_to_entity(node))

        logger.debug(f"Found {len(entities)} related entities for {entity_id}")
        return entities

    async def vector_search(
        self,
        query_embedding: VectorEmbedding,
        limit: int = 5,
        similarity_threshold: float = 0.7,
    ) -> List[Chunk]:
        """
        Perform vector similarity search using Neo4j vector index.
        """
        # Neo4j 5.x vector search query
        query = """
        CALL db.index.vector.queryNodes('chunk_embedding', $limit, $query_vector)
        YIELD node, score
        WHERE score >= $threshold
        RETURN node, score
        ORDER BY score DESC
        """

        parameters = {
            "query_vector": query_embedding.to_list(),
            "limit": limit,
            "threshold": similarity_threshold,
        }

        try:
            results = await self.connection.execute_query(query, parameters)
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            logger.warning("Falling back to brute-force similarity search")
            return await self._brute_force_vector_search(query_embedding, limit, similarity_threshold)

        chunks = []
        for record in results:
            node = record["node"]
            chunks.append(self._node_to_chunk(node))

        logger.debug(f"Vector search found {len(chunks)} chunks")
        return chunks

    async def _brute_force_vector_search(
        self,
        query_embedding: VectorEmbedding,
        limit: int = 5,
        similarity_threshold: float = 0.7,
    ) -> List[Chunk]:
        """
        Fallback vector search using brute-force comparison.

        Used when vector indexes are not available.
        """
        query = """
        MATCH (c:Chunk)
        WHERE c.embedding IS NOT NULL
        RETURN c
        """

        results = await self.connection.execute_query(query)

        # Calculate similarities in Python
        scored_chunks = []
        for record in results:
            node = record["c"]
            chunk = self._node_to_chunk(node)

            if chunk.embedding:
                chunk_embedding = VectorEmbedding.create(chunk.embedding)
                similarity = query_embedding.cosine_similarity(chunk_embedding)

                if similarity >= similarity_threshold:
                    scored_chunks.append((chunk, similarity))

        # Sort by similarity and take top K
        scored_chunks.sort(key=lambda x: x[1], reverse=True)
        chunks = [chunk for chunk, _ in scored_chunks[:limit]]

        logger.debug(f"Brute-force vector search found {len(chunks)} chunks")
        return chunks

    async def keyword_search(
        self,
        query: str,
        limit: int = 5,
    ) -> List[Chunk]:
        """
        Perform keyword/full-text search using Neo4j full-text index.
        """
        # Neo4j full-text search
        search_query = """
        CALL db.index.fulltext.queryNodes('chunk_content', $query)
        YIELD node, score
        RETURN node, score
        ORDER BY score DESC
        LIMIT $limit
        """

        parameters = {
            "query": query,
            "limit": limit,
        }

        try:
            results = await self.connection.execute_query(search_query, parameters)
        except Exception as e:
            logger.error(f"Full-text search failed: {e}")
            logger.warning("Falling back to CONTAINS search")
            return await self._contains_search(query, limit)

        chunks = []
        for record in results:
            node = record["node"]
            chunks.append(self._node_to_chunk(node))

        logger.debug(f"Keyword search found {len(chunks)} chunks")
        return chunks

    async def _contains_search(self, query: str, limit: int = 5) -> List[Chunk]:
        """
        Fallback keyword search using CONTAINS.
        """
        search_query = """
        MATCH (c:Chunk)
        WHERE c.content CONTAINS $query
        RETURN c
        LIMIT $limit
        """

        results = await self.connection.execute_query(
            search_query,
            {"query": query, "limit": limit}
        )

        chunks = [self._node_to_chunk(record["c"]) for record in results]
        logger.debug(f"CONTAINS search found {len(chunks)} chunks")
        return chunks

    async def hybrid_search(
        self,
        query: str,
        query_embedding: VectorEmbedding,
        limit: int = 5,
    ) -> RetrievalContext:
        """
        Perform hybrid search combining vector, keyword, and graph traversal.

        This is the main GraphRAG retrieval method.

        Steps:
        1. Vector search for semantic similarity
        2. Keyword search for exact matches
        3. Extract entities from top chunks
        4. Graph traversal to find related entities
        5. Merge results using Reciprocal Rank Fusion (RRF)
        """
        logger.info(f"Performing hybrid search for: {query}")

        # Step 1: Vector search
        vector_chunks = await self.vector_search(query_embedding, limit=limit)

        # Step 2: Keyword search
        keyword_chunks = await self.keyword_search(query, limit=limit)

        # Combine chunks (unique)
        all_chunks = list({chunk.id: chunk for chunk in vector_chunks + keyword_chunks}.values())

        # Step 3: Extract entities from chunks
        entity_ids = await self._extract_entities_from_chunks([c.id for c in all_chunks])

        # Step 4: Graph traversal to find related entities
        related_entity_ids = set()
        for entity_id in entity_ids[:5]:  # Traverse from top 5 entities
            related = await self.get_related_entities(entity_id, max_depth=2)
            related_entity_ids.update([e.id for e in related])

        # Step 5: Get relationships between entities
        relationship_data = await self._get_relationships_between_entities(list(entity_ids))

        # Calculate relevance scores using RRF
        relevance_scores = self._calculate_rrf_scores(
            vector_chunks, keyword_chunks, all_chunks
        )

        context = RetrievalContext(
            chunk_ids=[c.id for c in all_chunks[:limit]],
            entity_ids=list(entity_ids)[:limit],
            relationship_data=relationship_data,
            retrieval_method=RetrievalMethod.HYBRID,
            relevance_scores=relevance_scores,
            query=query,
            metadata={
                "vector_results": len(vector_chunks),
                "keyword_results": len(keyword_chunks),
                "total_entities": len(entity_ids),
                "related_entities": len(related_entity_ids),
            },
        )

        logger.info(f"Hybrid search complete: {context}")
        return context

    async def _extract_entities_from_chunks(self, chunk_ids: List[str]) -> List[str]:
        """
        Extract entities that appear in given chunks.
        """
        if not chunk_ids:
            return []

        query = """
        MATCH (c:Chunk)-[:MENTIONS]->(e:Entity)
        WHERE c.id IN $chunk_ids
        RETURN DISTINCT e.id as entity_id
        """

        results = await self.connection.execute_query(query, {"chunk_ids": chunk_ids})
        return [record["entity_id"] for record in results]

    async def _get_relationships_between_entities(
        self,
        entity_ids: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Get relationships between a set of entities.
        """
        if not entity_ids:
            return []

        query = """
        MATCH (source:Entity)-[r:RELATES]->(target:Entity)
        WHERE source.id IN $entity_ids AND target.id IN $entity_ids
        RETURN source.id as source_id,
               target.id as target_id,
               r.type as relation_type,
               r.strength as strength,
               r.evidence_text as evidence
        """

        results = await self.connection.execute_query(query, {"entity_ids": entity_ids})

        return [
            {
                "source": record["source_id"],
                "target": record["target_id"],
                "relation": record["relation_type"],
                "strength": record["strength"],
                "evidence": record.get("evidence"),
            }
            for record in results
        ]

    def _calculate_rrf_scores(
        self,
        vector_chunks: List[Chunk],
        keyword_chunks: List[Chunk],
        all_chunks: List[Chunk],
    ) -> Dict[str, float]:
        """
        Calculate Reciprocal Rank Fusion scores.

        RRF formula: score = sum(1 / (k + rank)) for each result list
        where k is a constant (typically 60)
        """
        k = 60
        scores = {}

        # Score from vector search
        for rank, chunk in enumerate(vector_chunks, start=1):
            scores[chunk.id] = scores.get(chunk.id, 0.0) + (1.0 / (k + rank))

        # Score from keyword search
        for rank, chunk in enumerate(keyword_chunks, start=1):
            scores[chunk.id] = scores.get(chunk.id, 0.0) + (1.0 / (k + rank))

        # Normalize scores to 0-1 range
        if scores:
            max_score = max(scores.values())
            scores = {cid: score / max_score for cid, score in scores.items()}

        return scores

    async def get_entity_neighbors(
        self,
        entity_id: str,
        max_neighbors: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Get immediate neighbors of an entity with relationship info.
        """
        query = """
        MATCH (e:Entity {id: $entity_id})-[r:RELATES]-(neighbor:Entity)
        RETURN neighbor, r, type(r) as rel_type
        LIMIT $max_neighbors
        """

        results = await self.connection.execute_query(
            query,
            {"entity_id": entity_id, "max_neighbors": max_neighbors}
        )

        neighbors = []
        for record in results:
            neighbor_node = record["neighbor"]
            relationship = record["r"]

            neighbors.append({
                "entity": self._node_to_entity(neighbor_node),
                "relationship_type": relationship.get("type"),
                "strength": relationship.get("strength", 0.0),
                "evidence": relationship.get("evidence_text"),
            })

        return neighbors

    async def find_path_between_entities(
        self,
        source_entity_id: str,
        target_entity_id: str,
        max_depth: int = 3,
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Find shortest path between two entities.
        """
        query = f"""
        MATCH path = shortestPath(
            (source:Entity {{id: $source_id}})-[*1..{max_depth}]-(target:Entity {{id: $target_id}})
        )
        RETURN path
        """

        results = await self.connection.execute_query(
            query,
            {"source_id": source_entity_id, "target_id": target_entity_id}
        )

        if not results:
            return None

        path = results[0]["path"]
        return self._parse_path(path)

    def _parse_path(self, path) -> List[Dict[str, Any]]:
        """Parse Neo4j path into list of nodes and relationships"""
        parsed = []

        for i, node in enumerate(path.nodes):
            parsed.append({
                "type": "entity",
                "entity": self._node_to_entity(node),
            })

            # Add relationship if not last node
            if i < len(path.relationships):
                rel = path.relationships[i]
                parsed.append({
                    "type": "relationship",
                    "relation_type": rel.get("type"),
                    "strength": rel.get("strength"),
                })

        return parsed

    async def delete_document_data(self, document_id: str) -> None:
        """
        Delete all data associated with a document.
        """
        # Delete chunks
        query = """
        MATCH (c:Chunk {parent_document_id: $document_id})
        DETACH DELETE c
        """
        await self.connection.execute_write(query, {"document_id": document_id})

        logger.info(f"Deleted all chunks for document {document_id}")

    async def get_statistics(self) -> Dict[str, Any]:
        """
        Get graph statistics.
        """
        stats = {}

        # Entity count
        result = await self.connection.execute_query("MATCH (e:Entity) RETURN count(e) as count")
        stats["entity_count"] = result[0]["count"] if result else 0

        # Chunk count
        result = await self.connection.execute_query("MATCH (c:Chunk) RETURN count(c) as count")
        stats["chunk_count"] = result[0]["count"] if result else 0

        # Relationship count
        result = await self.connection.execute_query("MATCH ()-[r:RELATES]->() RETURN count(r) as count")
        stats["relationship_count"] = result[0]["count"] if result else 0

        # Entity types distribution
        result = await self.connection.execute_query(
            "MATCH (e:Entity) RETURN e.entity_type as type, count(e) as count"
        )
        stats["entity_types"] = {record["type"]: record["count"] for record in result}

        logger.info(f"Graph statistics: {stats}")
        return stats

    def _node_to_entity(self, node) -> Entity:
        """Convert Neo4j node to Entity domain object"""
        return Entity(
            id=node["id"],
            name=node["name"],
            entity_type=EntityType(node["entity_type"]),
            description=node["description"],
            source_document_ids=node.get("source_document_ids", []),
            confidence_score=node["confidence_score"],
            embedding=node.get("embedding"),
            metadata=node.get("metadata", {}),
        )

    def _node_to_chunk(self, node) -> Chunk:
        """Convert Neo4j node to Chunk domain object"""
        return Chunk(
            id=node["id"],
            content=node["content"],
            embedding=node.get("embedding", []),
            chunk_index=node["chunk_index"],
            parent_document_id=node["parent_document_id"],
            token_count=node["token_count"],
            metadata=node.get("metadata", {}),
        )
