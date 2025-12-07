"""
Entity Extraction Service

Extracts entities and relationships from text using LLM.
"""

import logging
from typing import List, Tuple

from ...domain.entities import Entity, Chunk
from ...domain.value_objects import GraphTriplet, Relationship
from ...domain.enums import EntityType
from ...domain.repositories import ILLMService


logger = logging.getLogger(__name__)


class EntityExtractor:
    """
    Service for extracting entities and relationships from text.

    Uses LLM to identify:
    - Named entities (people, organizations, concepts, etc.)
    - Relationships between entities (triplets)
    """

    def __init__(self, llm_service: ILLMService):
        """
        Initialize entity extractor.

        Args:
            llm_service: LLM service for extraction
        """
        self.llm_service = llm_service
        logger.info("Entity extractor initialized")

    async def extract_from_chunk(
        self,
        chunk: Chunk,
    ) -> Tuple[List[Entity], List[GraphTriplet]]:
        """
        Extract entities and relationships from a chunk.

        Args:
            chunk: Chunk to extract from

        Returns:
            Tuple of (entities, triplets)
        """
        logger.debug(f"Extracting entities from chunk {chunk.id}")

        # Extract entities
        entity_data = await self.llm_service.extract_entities(
            text=chunk.content,
            context=None,
        )

        # Create Entity objects
        entities = []
        for ent_dict in entity_data:
            try:
                entity = Entity.create(
                    name=ent_dict["name"],
                    entity_type=EntityType(ent_dict["type"].lower()),
                    description=ent_dict.get("description", ""),
                    source_document_id=chunk.parent_document_id,
                    confidence_score=ent_dict.get("confidence", 0.8),
                    metadata={
                        "source_chunk_id": chunk.id,
                        "extraction_method": "llm",
                    },
                )
                entities.append(entity)
            except (KeyError, ValueError) as e:
                logger.warning(f"Invalid entity format: {ent_dict}, error: {e}")
                continue

        # Extract relationships (focus on extracted entities)
        entity_names = [e.name for e in entities]
        triplets = await self.llm_service.extract_relationships(
            text=chunk.content,
            entities=entity_names if entity_names else None,
        )

        # Add chunk ID to triplets
        triplets = [
            GraphTriplet(
                subject=t.subject,
                predicate=t.predicate,
                object=t.object,
                confidence_score=t.confidence_score,
                source_chunk_id=chunk.id,
                metadata=t.metadata,
            )
            for t in triplets
        ]

        logger.info(f"Extracted {len(entities)} entities and {len(triplets)} relationships "
                   f"from chunk {chunk.id}")

        return entities, triplets

    async def extract_from_chunks(
        self,
        chunks: List[Chunk],
    ) -> Tuple[List[Entity], List[GraphTriplet]]:
        """
        Extract entities and relationships from multiple chunks.

        Args:
            chunks: List of chunks to extract from

        Returns:
            Tuple of (merged_entities, all_triplets)
        """
        logger.info(f"Extracting entities from {len(chunks)} chunks")

        all_entities = []
        all_triplets = []

        # Extract from each chunk
        for chunk in chunks:
            entities, triplets = await self.extract_from_chunk(chunk)
            all_entities.extend(entities)
            all_triplets.extend(triplets)

        # Merge duplicate entities (same name)
        merged_entities = self._merge_duplicate_entities(all_entities)

        logger.info(f"Extracted total: {len(merged_entities)} unique entities, "
                   f"{len(all_triplets)} relationships")

        return merged_entities, all_triplets

    def _merge_duplicate_entities(self, entities: List[Entity]) -> List[Entity]:
        """
        Merge entities with the same name.

        Args:
            entities: List of entities (may contain duplicates)

        Returns:
            List of merged entities
        """
        # Group entities by name
        entity_groups = {}
        for entity in entities:
            name_normalized = entity.name.lower().strip()
            if name_normalized not in entity_groups:
                entity_groups[name_normalized] = []
            entity_groups[name_normalized].append(entity)

        # Merge each group
        merged_entities = []
        for name, group in entity_groups.items():
            if len(group) == 1:
                merged_entities.append(group[0])
            else:
                # Merge multiple entities
                merged = group[0]
                for entity in group[1:]:
                    merged = merged.merge_with(entity)
                merged_entities.append(merged)

        logger.debug(f"Merged {len(entities)} entities into {len(merged_entities)} unique entities")

        return merged_entities

    def create_relationships_from_triplets(
        self,
        triplets: List[GraphTriplet],
        entity_map: dict[str, str],
    ) -> List[Relationship]:
        """
        Convert triplets to Relationship objects.

        Args:
            triplets: List of triplets
            entity_map: Map of entity names to entity IDs

        Returns:
            List of Relationships
        """
        relationships = []

        for triplet in triplets:
            # Find entity IDs for subject and object
            subject_id = entity_map.get(triplet.subject.lower().strip())
            object_id = entity_map.get(triplet.object.lower().strip())

            if not subject_id or not object_id:
                logger.debug(f"Skipping triplet with unknown entities: {triplet}")
                continue

            # Create relationship
            relationship = Relationship(
                source_entity_id=subject_id,
                target_entity_id=object_id,
                relation_type=triplet.predicate,
                strength=triplet.confidence_score,
                evidence_text=None,  # Could extract from chunk
                source_chunk_ids=[triplet.source_chunk_id] if triplet.source_chunk_id else None,
                bidirectional=False,
                metadata=triplet.metadata,
            )

            relationships.append(relationship)

        logger.info(f"Created {len(relationships)} relationships from {len(triplets)} triplets")

        return relationships
