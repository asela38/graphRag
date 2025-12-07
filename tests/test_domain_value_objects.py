"""
Unit tests for domain value objects

Tests immutable value objects and their business logic.
"""

import pytest
import math

from src.domain.value_objects import GraphTriplet, Relationship, VectorEmbedding, RetrievalContext
from src.domain.enums import RelationType, RetrievalMethod


class TestGraphTriplet:
    """Test GraphTriplet value object"""

    def test_create_triplet(self):
        """Test triplet creation"""
        triplet = GraphTriplet(
            subject="Python",
            predicate=RelationType.USED_FOR,
            object="Web Development",
            confidence_score=0.9,
        )

        assert triplet.subject == "Python"
        assert triplet.predicate == RelationType.USED_FOR
        assert triplet.object == "Web Development"
        assert triplet.confidence_score == 0.9

    def test_triplet_immutability(self):
        """Test that triplets are immutable"""
        triplet = GraphTriplet(
            subject="Python",
            predicate=RelationType.USED_FOR,
            object="Web Development",
            confidence_score=0.9,
        )

        with pytest.raises(Exception):  # dataclass frozen
            triplet.subject = "Java"

    def test_triplet_validation_empty_subject(self):
        """Test validation fails with empty subject"""
        with pytest.raises(ValueError, match="Subject cannot be empty"):
            GraphTriplet(
                subject="",
                predicate=RelationType.RELATES_TO,
                object="Test",
                confidence_score=0.8,
            )

    def test_triplet_validation_invalid_confidence(self):
        """Test validation fails with invalid confidence"""
        with pytest.raises(ValueError, match="between 0 and 1"):
            GraphTriplet(
                subject="A",
                predicate=RelationType.RELATES_TO,
                object="B",
                confidence_score=1.5,
            )

    def test_triplet_to_tuple(self):
        """Test conversion to tuple"""
        triplet = GraphTriplet(
            subject="Python",
            predicate=RelationType.USED_FOR,
            object="Web Development",
            confidence_score=0.9,
        )

        tup = triplet.to_tuple()
        assert tup == ("Python", "used_for", "Web Development")

    def test_triplet_reverse(self):
        """Test reversing triplet direction"""
        triplet = GraphTriplet(
            subject="Python",
            predicate=RelationType.USES,
            object="Django",
            confidence_score=0.9,
        )

        reversed_triplet = triplet.reverse()

        assert reversed_triplet.subject == "Django"
        assert reversed_triplet.object == "Python"
        # USES should reverse to USED_FOR
        assert reversed_triplet.predicate == RelationType.USED_FOR


class TestRelationship:
    """Test Relationship value object"""

    def test_create_relationship(self):
        """Test relationship creation"""
        rel = Relationship(
            source_entity_id="entity1",
            target_entity_id="entity2",
            relation_type=RelationType.DEPENDS_ON,
            strength=0.85,
        )

        assert rel.source_entity_id == "entity1"
        assert rel.target_entity_id == "entity2"
        assert rel.relation_type == RelationType.DEPENDS_ON
        assert rel.strength == 0.85

    def test_relationship_validation_same_entity(self):
        """Test validation fails when source == target"""
        with pytest.raises(ValueError, match="from entity to itself"):
            Relationship(
                source_entity_id="entity1",
                target_entity_id="entity1",
                relation_type=RelationType.RELATES_TO,
                strength=0.8,
            )

    def test_relationship_has_evidence(self):
        """Test has_evidence method"""
        rel_with_evidence = Relationship(
            source_entity_id="e1",
            target_entity_id="e2",
            relation_type=RelationType.RELATES_TO,
            strength=0.8,
            evidence_text="Found in document",
        )

        assert rel_with_evidence.has_evidence() is True

        rel_without = Relationship(
            source_entity_id="e1",
            target_entity_id="e2",
            relation_type=RelationType.RELATES_TO,
            strength=0.8,
        )

        assert rel_without.has_evidence() is False

    def test_relationship_is_strong(self):
        """Test is_strong method"""
        strong_rel = Relationship(
            source_entity_id="e1",
            target_entity_id="e2",
            relation_type=RelationType.DEPENDS_ON,
            strength=0.9,
        )

        assert strong_rel.is_strong(threshold=0.7) is True

        weak_rel = Relationship(
            source_entity_id="e1",
            target_entity_id="e2",
            relation_type=RelationType.RELATES_TO,
            strength=0.5,
        )

        assert weak_rel.is_strong(threshold=0.7) is False


class TestVectorEmbedding:
    """Test VectorEmbedding value object"""

    def test_create_embedding(self):
        """Test embedding creation"""
        vector = [0.1, 0.2, 0.3, 0.4, 0.5]
        embedding = VectorEmbedding.create(
            vector=vector,
            model="text-embedding-3-small",
        )

        assert embedding.vector == vector
        assert embedding.model == "text-embedding-3-small"
        assert embedding.dimensions == 5

    def test_embedding_validation_wrong_dimensions(self):
        """Test validation fails when vector length != dimensions"""
        with pytest.raises(ValueError, match="does not match"):
            VectorEmbedding(
                vector=[0.1, 0.2, 0.3],
                model="test",
                dimensions=5,  # Wrong: vector has 3 elements
            )

    def test_embedding_magnitude(self):
        """Test magnitude calculation"""
        # Vector [3, 4] has magnitude 5
        embedding = VectorEmbedding.create(vector=[3.0, 4.0])

        assert embedding.magnitude() == 5.0

    def test_embedding_normalize(self):
        """Test normalization"""
        embedding = VectorEmbedding.create(vector=[3.0, 4.0])

        normalized = embedding.normalize()

        # Magnitude of normalized vector should be 1.0
        assert abs(normalized.magnitude() - 1.0) < 0.0001

        # Normalized vector should be [0.6, 0.8]
        assert abs(normalized.vector[0] - 0.6) < 0.0001
        assert abs(normalized.vector[1] - 0.8) < 0.0001

    def test_embedding_cosine_similarity(self):
        """Test cosine similarity calculation"""
        embedding1 = VectorEmbedding.create(vector=[1.0, 0.0, 0.0])
        embedding2 = VectorEmbedding.create(vector=[1.0, 0.0, 0.0])

        # Identical vectors should have similarity 1.0
        similarity = embedding1.cosine_similarity(embedding2)
        assert abs(similarity - 1.0) < 0.0001

        embedding3 = VectorEmbedding.create(vector=[0.0, 1.0, 0.0])

        # Orthogonal vectors should have similarity 0.0
        similarity = embedding1.cosine_similarity(embedding3)
        assert abs(similarity - 0.0) < 0.0001

    def test_embedding_is_similar_to(self):
        """Test is_similar_to method"""
        embedding1 = VectorEmbedding.create(vector=[1.0, 0.0])
        embedding2 = VectorEmbedding.create(vector=[0.9, 0.1])

        # Should be similar with low threshold
        assert embedding1.is_similar_to(embedding2, threshold=0.7) is True

        # Should not be similar with high threshold
        assert embedding1.is_similar_to(embedding2, threshold=0.99) is False

    def test_embedding_zero_vector(self):
        """Test zero vector creation"""
        zero_emb = VectorEmbedding.zero_vector(dimensions=5)

        assert len(zero_emb.vector) == 5
        assert all(v == 0.0 for v in zero_emb.vector)


class TestRetrievalContext:
    """Test RetrievalContext value object"""

    def test_create_context(self):
        """Test retrieval context creation"""
        context = RetrievalContext.create(
            query="What is Python?",
            retrieval_method=RetrievalMethod.HYBRID,
            chunk_ids=["chunk1", "chunk2"],
            entity_ids=["entity1"],
            relevance_scores={"chunk1": 0.9, "chunk2": 0.8},
        )

        assert context.query == "What is Python?"
        assert context.retrieval_method == RetrievalMethod.HYBRID
        assert len(context.chunk_ids) == 2
        assert len(context.entity_ids) == 1

    def test_context_validation_empty_query(self):
        """Test validation fails with empty query"""
        with pytest.raises(ValueError, match="Query cannot be empty"):
            RetrievalContext(
                chunk_ids=[],
                entity_ids=[],
                relationship_data=[],
                retrieval_method=RetrievalMethod.VECTOR_SEARCH,
                relevance_scores={},
                query="",
            )

    def test_context_has_methods(self):
        """Test has_chunks, has_entities, has_relationships"""
        context = RetrievalContext.create(
            query="Test",
            retrieval_method=RetrievalMethod.HYBRID,
            chunk_ids=["chunk1"],
            entity_ids=["entity1"],
            relationship_data=[{"source": "e1", "target": "e2"}],
        )

        assert context.has_chunks() is True
        assert context.has_entities() is True
        assert context.has_relationships() is True

        empty_context = RetrievalContext.create(
            query="Test",
            retrieval_method=RetrievalMethod.VECTOR_SEARCH,
        )

        assert empty_context.is_empty() is True

    def test_context_counts(self):
        """Test count methods"""
        context = RetrievalContext.create(
            query="Test",
            retrieval_method=RetrievalMethod.HYBRID,
            chunk_ids=["c1", "c2", "c3"],
            entity_ids=["e1", "e2"],
            relationship_data=[{"r": 1}],
        )

        assert context.chunk_count() == 3
        assert context.entity_count() == 2
        assert context.relationship_count() == 1
        assert context.total_items() == 6

    def test_context_get_top_chunks(self):
        """Test getting top chunks by relevance"""
        context = RetrievalContext.create(
            query="Test",
            retrieval_method=RetrievalMethod.HYBRID,
            chunk_ids=["c1", "c2", "c3"],
            relevance_scores={"c1": 0.9, "c2": 0.7, "c3": 0.8},
        )

        top_chunks = context.get_top_chunks(limit=2)

        # Should return top 2 by score: c1 (0.9), c3 (0.8)
        assert len(top_chunks) == 2
        assert top_chunks[0] == "c1"
        assert top_chunks[1] == "c3"

    def test_context_average_relevance(self):
        """Test average relevance calculation"""
        context = RetrievalContext.create(
            query="Test",
            retrieval_method=RetrievalMethod.HYBRID,
            chunk_ids=["c1", "c2"],
            relevance_scores={"c1": 0.8, "c2": 0.6},
        )

        avg = context.get_average_relevance()
        assert abs(avg - 0.7) < 0.0001

    def test_context_merge(self):
        """Test merging two contexts"""
        context1 = RetrievalContext.create(
            query="Test",
            retrieval_method=RetrievalMethod.VECTOR_SEARCH,
            chunk_ids=["c1", "c2"],
            relevance_scores={"c1": 0.9, "c2": 0.7},
        )

        context2 = RetrievalContext.create(
            query="Test",
            retrieval_method=RetrievalMethod.KEYWORD_SEARCH,
            chunk_ids=["c2", "c3"],
            relevance_scores={"c2": 0.8, "c3": 0.6},
        )

        merged = context1.merge_with(context2)

        # Should combine unique chunks
        assert len(merged.chunk_ids) == 3
        assert "c1" in merged.chunk_ids
        assert "c3" in merged.chunk_ids

        # Should be HYBRID when merging different methods
        assert merged.retrieval_method == RetrievalMethod.HYBRID

        # c2 appears in both with scores 0.7 and 0.8, should be averaged
        assert "c2" in merged.relevance_scores
