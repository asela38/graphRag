"""
LLM Service Interface

Defines the contract for LLM operations (OpenAI, Anthropic, etc.).
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, AsyncIterator

from ..value_objects import VectorEmbedding, GraphTriplet
from ..enums import EntityType


class ILLMService(ABC):
    """
    Interface for Large Language Model operations.

    This abstracts the LLM provider (OpenAI, Anthropic, etc.) from
    the domain logic, following the Dependency Inversion Principle.

    Responsibilities:
    - Generate embeddings for semantic search
    - Extract entities from text
    - Extract relationships (triplets) from text
    - Generate answers using retrieved context
    - Stream responses for real-time UX
    """

    @abstractmethod
    async def generate_embedding(self, text: str) -> VectorEmbedding:
        """
        Generate vector embedding for text.

        Args:
            text: Text to embed

        Returns:
            VectorEmbedding
        """
        pass

    @abstractmethod
    async def generate_embeddings(self, texts: List[str]) -> List[VectorEmbedding]:
        """
        Generate embeddings for multiple texts in batch.

        Args:
            texts: List of texts to embed

        Returns:
            List of VectorEmbeddings
        """
        pass

    @abstractmethod
    async def extract_entities(
        self,
        text: str,
        context: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Extract entities from text using LLM.

        Returns entities in format:
        {
            "name": "Python",
            "type": "TECHNOLOGY",
            "description": "Programming language",
            "confidence": 0.95
        }

        Args:
            text: Text to extract entities from
            context: Optional surrounding context

        Returns:
            List of entity dictionaries
        """
        pass

    @abstractmethod
    async def extract_relationships(
        self,
        text: str,
        entities: Optional[List[str]] = None,
    ) -> List[GraphTriplet]:
        """
        Extract relationships (triplets) from text.

        If entities are provided, focus on finding relationships between
        those specific entities.

        Args:
            text: Text to extract relationships from
            entities: Optional list of entity names to focus on

        Returns:
            List of GraphTriplets
        """
        pass

    @abstractmethod
    async def generate_answer(
        self,
        query: str,
        context_chunks: List[str],
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """
        Generate answer to query using retrieved context.

        Args:
            query: User question
            context_chunks: Retrieved text chunks
            conversation_history: Optional chat history

        Returns:
            Generated answer
        """
        pass

    @abstractmethod
    async def generate_answer_stream(
        self,
        query: str,
        context_chunks: List[str],
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> AsyncIterator[str]:
        """
        Generate answer with streaming for real-time UX.

        Args:
            query: User question
            context_chunks: Retrieved text chunks
            conversation_history: Optional chat history

        Yields:
            Answer tokens as they're generated
        """
        pass

    @abstractmethod
    async def classify_entity_type(self, entity_name: str, context: str) -> EntityType:
        """
        Classify an entity's type using LLM.

        Args:
            entity_name: Entity name
            context: Surrounding context

        Returns:
            EntityType classification
        """
        pass

    @abstractmethod
    async def summarize_text(
        self,
        text: str,
        max_length: int = 200,
    ) -> str:
        """
        Generate a summary of text.

        Useful for creating entity descriptions.

        Args:
            text: Text to summarize
            max_length: Maximum summary length in characters

        Returns:
            Summary text
        """
        pass

    @abstractmethod
    async def expand_query(self, query: str) -> List[str]:
        """
        Expand a query into multiple related queries.

        Useful for improving retrieval coverage.

        Args:
            query: Original query

        Returns:
            List of expanded/related queries
        """
        pass

    @abstractmethod
    async def check_answer_quality(
        self,
        question: str,
        answer: str,
        context: List[str],
    ) -> Dict[str, Any]:
        """
        Evaluate answer quality (faithfulness, relevance).

        Args:
            question: Original question
            answer: Generated answer
            context: Context used

        Returns:
            Dict with quality metrics (faithfulness, relevance, etc.)
        """
        pass

    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the LLM model being used.

        Returns:
            Dict with model name, version, capabilities, etc.
        """
        pass
