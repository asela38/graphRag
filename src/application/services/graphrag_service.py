"""
GraphRAG Service

Handles queries using knowledge graph and LLM generation.
"""

import logging
from typing import List, AsyncIterator, Optional

from ...domain.value_objects import RetrievalContext
from ...domain.entities import Chunk
from ...domain.repositories import IGraphRepository, ILLMService


logger = logging.getLogger(__name__)


class GraphRAGService:
    """
    Application service for GraphRAG queries.

    Orchestrates:
    1. Query understanding
    2. Hybrid retrieval (vector + keyword + graph)
    3. Context preparation
    4. Answer generation
    5. Source attribution
    """

    def __init__(
        self,
        graph_repo: IGraphRepository,
        llm_service: ILLMService,
        retrieval_limit: int = 5,
    ):
        """
        Initialize GraphRAG service.

        Args:
            graph_repo: Graph repository
            llm_service: LLM service
            retrieval_limit: Number of chunks to retrieve
        """
        self.graph_repo = graph_repo
        self.llm_service = llm_service
        self.retrieval_limit = retrieval_limit

        logger.info("GraphRAG service initialized")

    async def query(
        self,
        question: str,
        conversation_history: Optional[List[dict]] = None,
    ) -> tuple[str, RetrievalContext]:
        """
        Query the knowledge graph and generate an answer.

        Args:
            question: User question
            conversation_history: Optional conversation history

        Returns:
            Tuple of (answer, retrieval_context)
        """
        logger.info(f"Processing query: {question}")

        # 1. Generate query embedding
        query_embedding = await self.llm_service.generate_embedding(question)

        # 2. Perform hybrid retrieval
        retrieval_context = await self.graph_repo.hybrid_search(
            query=question,
            query_embedding=query_embedding,
            limit=self.retrieval_limit,
        )

        logger.info(f"Retrieved context: {retrieval_context}")

        # 3. Get chunk content
        chunks = await self._get_chunks_by_ids(retrieval_context.chunk_ids)
        context_texts = [chunk.content for chunk in chunks]

        # 4. Generate answer
        answer = await self.llm_service.generate_answer(
            query=question,
            context_chunks=context_texts,
            conversation_history=conversation_history,
        )

        logger.info(f"Generated answer ({len(answer)} chars)")

        return answer, retrieval_context

    async def query_stream(
        self,
        question: str,
        conversation_history: Optional[List[dict]] = None,
    ) -> AsyncIterator[tuple[str, Optional[RetrievalContext]]]:
        """
        Query with streaming response.

        Args:
            question: User question
            conversation_history: Optional conversation history

        Yields:
            Tuples of (answer_token, retrieval_context)
            First yield includes retrieval_context, rest have None
        """
        logger.info(f"Processing streaming query: {question}")

        # 1. Generate query embedding
        query_embedding = await self.llm_service.generate_embedding(question)

        # 2. Perform hybrid retrieval
        retrieval_context = await self.graph_repo.hybrid_search(
            query=question,
            query_embedding=query_embedding,
            limit=self.retrieval_limit,
        )

        logger.info(f"Retrieved context: {retrieval_context}")

        # 3. Get chunk content
        chunks = await self._get_chunks_by_ids(retrieval_context.chunk_ids)
        context_texts = [chunk.content for chunk in chunks]

        # 4. Stream answer
        first_token = True
        async for token in self.llm_service.generate_answer_stream(
            query=question,
            context_chunks=context_texts,
            conversation_history=conversation_history,
        ):
            # Include retrieval context with first token
            if first_token:
                yield token, retrieval_context
                first_token = False
            else:
                yield token, None

    async def _get_chunks_by_ids(self, chunk_ids: List[str]) -> List[Chunk]:
        """
        Get chunks by IDs.

        Args:
            chunk_ids: List of chunk IDs

        Returns:
            List of chunks (in order)
        """
        chunks = []
        for chunk_id in chunk_ids:
            chunk = await self.graph_repo.get_chunk_by_id(chunk_id)
            if chunk:
                chunks.append(chunk)

        return chunks

    async def expand_query(self, question: str) -> List[str]:
        """
        Expand query into multiple variants for better retrieval.

        Args:
            question: Original question

        Returns:
            List of query variants
        """
        return await self.llm_service.expand_query(question)

    async def evaluate_answer(
        self,
        question: str,
        answer: str,
        retrieval_context: RetrievalContext,
    ) -> dict:
        """
        Evaluate answer quality.

        Args:
            question: Original question
            answer: Generated answer
            retrieval_context: Context used for generation

        Returns:
            Dict with quality metrics
        """
        # Get chunk content for evaluation
        chunks = await self._get_chunks_by_ids(retrieval_context.chunk_ids)
        context_texts = [chunk.content for chunk in chunks]

        # Evaluate
        quality = await self.llm_service.check_answer_quality(
            question=question,
            answer=answer,
            context=context_texts,
        )

        return quality
