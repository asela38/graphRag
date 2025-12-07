"""
OpenAI LLM Service Implementation

Implements ILLMService interface using OpenAI API.
"""

import logging
import json
from typing import List, Dict, Any, Optional, AsyncIterator

from openai import AsyncOpenAI
from openai.types.chat import ChatCompletion

from ...domain.value_objects import VectorEmbedding, GraphTriplet
from ...domain.enums import EntityType, RelationType
from ...domain.repositories import ILLMService


logger = logging.getLogger(__name__)


class OpenAIService(ILLMService):
    """
    OpenAI implementation of LLM service.

    Uses OpenAI API for:
    - Embeddings (text-embedding-3-small)
    - Entity extraction (GPT-4)
    - Relationship extraction (GPT-4)
    - Answer generation (GPT-4)
    """

    def __init__(
        self,
        api_key: str,
        embedding_model: str = "text-embedding-3-small",
        chat_model: str = "gpt-4",
        temperature: float = 0.0,
    ):
        """
        Initialize OpenAI service.

        Args:
            api_key: OpenAI API key
            embedding_model: Model for embeddings
            chat_model: Model for chat completions
            temperature: Temperature for generation (0.0 = deterministic)
        """
        self.client = AsyncOpenAI(api_key=api_key)
        self.embedding_model = embedding_model
        self.chat_model = chat_model
        self.temperature = temperature

        logger.info(f"OpenAI service initialized with models: "
                   f"embedding={embedding_model}, chat={chat_model}")

    async def generate_embedding(self, text: str) -> VectorEmbedding:
        """Generate vector embedding for text"""
        try:
            response = await self.client.embeddings.create(
                model=self.embedding_model,
                input=text,
            )

            embedding_data = response.data[0].embedding

            return VectorEmbedding.create(
                vector=embedding_data,
                model=self.embedding_model,
                metadata={"text_length": len(text)},
            )

        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            raise

    async def generate_embeddings(self, texts: List[str]) -> List[VectorEmbedding]:
        """Generate embeddings for multiple texts in batch"""
        if not texts:
            return []

        try:
            response = await self.client.embeddings.create(
                model=self.embedding_model,
                input=texts,
            )

            embeddings = []
            for i, embedding_data in enumerate(response.data):
                embeddings.append(
                    VectorEmbedding.create(
                        vector=embedding_data.embedding,
                        model=self.embedding_model,
                        metadata={"text_length": len(texts[i])},
                    )
                )

            logger.debug(f"Generated {len(embeddings)} embeddings")
            return embeddings

        except Exception as e:
            logger.error(f"Batch embedding generation failed: {e}")
            raise

    async def extract_entities(
        self,
        text: str,
        context: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Extract entities from text using LLM.
        """
        system_prompt = """You are an expert at extracting entities from text.

Extract all important entities (people, organizations, concepts, technologies, locations, events, products).

For each entity, provide:
- name: Entity name
- type: One of [PERSON, ORGANIZATION, CONCEPT, TECHNOLOGY, LOCATION, EVENT, PRODUCT, OTHER]
- description: Brief description (1-2 sentences)
- confidence: Confidence score (0.0-1.0)

Return a JSON array of entities."""

        user_prompt = f"Extract entities from this text:\n\n{text}"
        if context:
            user_prompt += f"\n\nContext:\n{context}"

        try:
            response = await self.client.chat.completions.create(
                model=self.chat_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=self.temperature,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content
            result = json.loads(content)

            # Handle both {"entities": [...]} and direct array formats
            entities = result.get("entities", result) if isinstance(result, dict) else result

            logger.debug(f"Extracted {len(entities)} entities")
            return entities

        except Exception as e:
            logger.error(f"Entity extraction failed: {e}")
            return []

    async def extract_relationships(
        self,
        text: str,
        entities: Optional[List[str]] = None,
    ) -> List[GraphTriplet]:
        """
        Extract relationships (triplets) from text.
        """
        entity_context = ""
        if entities:
            entity_context = f"\n\nFocus on relationships involving these entities: {', '.join(entities)}"

        system_prompt = """You are an expert at extracting relationships from text.

Extract relationships in the form of (subject, predicate, object) triplets.

Predicate types: RELATES_TO, USES, USED_FOR, PART_OF, DEPENDS_ON, SIMILAR_TO, CAUSES, CREATED_BY, MENTIONS, CONTRADICTS, SUPPORTS

For each relationship, provide:
- subject: Subject entity name
- predicate: Relationship type
- object: Object entity name
- confidence: Confidence score (0.0-1.0)

Return a JSON array of triplets."""

        user_prompt = f"Extract relationships from this text:\n\n{text}{entity_context}"

        try:
            response = await self.client.chat.completions.create(
                model=self.chat_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=self.temperature,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content
            result = json.loads(content)

            # Handle both {"triplets": [...]} and direct array formats
            triplets_data = result.get("triplets", result.get("relationships", result))
            if isinstance(triplets_data, dict):
                triplets_data = []

            triplets = []
            for t in triplets_data:
                try:
                    triplet = GraphTriplet(
                        subject=t["subject"],
                        predicate=RelationType(t["predicate"].upper()),
                        object=t["object"],
                        confidence_score=t.get("confidence", 1.0),
                        source_chunk_id=None,
                        metadata={"extracted_from": "llm"},
                    )
                    triplets.append(triplet)
                except (KeyError, ValueError) as e:
                    logger.warning(f"Invalid triplet format: {t}, error: {e}")
                    continue

            logger.debug(f"Extracted {len(triplets)} relationships")
            return triplets

        except Exception as e:
            logger.error(f"Relationship extraction failed: {e}")
            return []

    async def generate_answer(
        self,
        query: str,
        context_chunks: List[str],
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """
        Generate answer to query using retrieved context.
        """
        # Build context from chunks
        context_text = "\n\n---\n\n".join(
            [f"Source {i+1}:\n{chunk}" for i, chunk in enumerate(context_chunks)]
        )

        system_prompt = """You are a helpful AI assistant that answers questions based on provided context.

Rules:
1. Answer based ONLY on the provided context
2. If the context doesn't contain enough information, say so
3. Cite sources when possible (e.g., "According to Source 2...")
4. Be concise but comprehensive
5. If context is contradictory, acknowledge it"""

        messages = [{"role": "system", "content": system_prompt}]

        # Add conversation history
        if conversation_history:
            messages.extend(conversation_history[-5:])  # Last 5 messages

        # Add current query with context
        user_message = f"Context:\n\n{context_text}\n\n---\n\nQuestion: {query}"
        messages.append({"role": "user", "content": user_message})

        try:
            response = await self.client.chat.completions.create(
                model=self.chat_model,
                messages=messages,
                temperature=self.temperature,
            )

            answer = response.choices[0].message.content
            logger.debug(f"Generated answer ({len(answer)} chars)")
            return answer

        except Exception as e:
            logger.error(f"Answer generation failed: {e}")
            raise

    async def generate_answer_stream(
        self,
        query: str,
        context_chunks: List[str],
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> AsyncIterator[str]:
        """
        Generate answer with streaming for real-time UX.
        """
        # Build context from chunks
        context_text = "\n\n---\n\n".join(
            [f"Source {i+1}:\n{chunk}" for i, chunk in enumerate(context_chunks)]
        )

        system_prompt = """You are a helpful AI assistant that answers questions based on provided context.

Rules:
1. Answer based ONLY on the provided context
2. If the context doesn't contain enough information, say so
3. Cite sources when possible (e.g., "According to Source 2...")
4. Be concise but comprehensive
5. If context is contradictory, acknowledge it"""

        messages = [{"role": "system", "content": system_prompt}]

        # Add conversation history
        if conversation_history:
            messages.extend(conversation_history[-5:])

        # Add current query with context
        user_message = f"Context:\n\n{context_text}\n\n---\n\nQuestion: {query}"
        messages.append({"role": "user", "content": user_message})

        try:
            stream = await self.client.chat.completions.create(
                model=self.chat_model,
                messages=messages,
                temperature=self.temperature,
                stream=True,
            )

            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"Streaming answer generation failed: {e}")
            raise

    async def classify_entity_type(self, entity_name: str, context: str) -> EntityType:
        """
        Classify an entity's type using LLM.
        """
        system_prompt = """Classify the entity type.

Types: PERSON, ORGANIZATION, CONCEPT, TECHNOLOGY, LOCATION, EVENT, PRODUCT, OTHER

Return only the type name."""

        user_prompt = f"Entity: {entity_name}\n\nContext: {context}\n\nType:"

        try:
            response = await self.client.chat.completions.create(
                model=self.chat_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.0,
                max_tokens=10,
            )

            type_str = response.choices[0].message.content.strip().upper()

            # Try to map to EntityType
            try:
                return EntityType(type_str.lower())
            except ValueError:
                logger.warning(f"Unknown entity type: {type_str}, defaulting to OTHER")
                return EntityType.OTHER

        except Exception as e:
            logger.error(f"Entity type classification failed: {e}")
            return EntityType.OTHER

    async def summarize_text(
        self,
        text: str,
        max_length: int = 200,
    ) -> str:
        """
        Generate a summary of text.
        """
        system_prompt = f"""Summarize the following text in {max_length} characters or less.

Be concise and capture the key points."""

        try:
            response = await self.client.chat.completions.create(
                model=self.chat_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": text},
                ],
                temperature=0.3,
                max_tokens=max_length // 4,  # Rough token estimate
            )

            summary = response.choices[0].message.content
            return summary

        except Exception as e:
            logger.error(f"Text summarization failed: {e}")
            return text[:max_length]  # Fallback to truncation

    async def expand_query(self, query: str) -> List[str]:
        """
        Expand a query into multiple related queries.
        """
        system_prompt = """Generate 3 alternative phrasings of the query to improve search coverage.

Return a JSON array of query strings."""

        try:
            response = await self.client.chat.completions.create(
                model=self.chat_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Query: {query}"},
                ],
                temperature=0.7,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content
            result = json.loads(content)

            # Handle various response formats
            queries = result.get("queries", result.get("expansions", [query]))
            if isinstance(queries, str):
                queries = [queries]

            # Always include original query
            if query not in queries:
                queries.insert(0, query)

            logger.debug(f"Expanded query into {len(queries)} variants")
            return queries[:5]  # Limit to 5 queries

        except Exception as e:
            logger.error(f"Query expansion failed: {e}")
            return [query]  # Fallback to original

    async def check_answer_quality(
        self,
        question: str,
        answer: str,
        context: List[str],
    ) -> Dict[str, Any]:
        """
        Evaluate answer quality (faithfulness, relevance).
        """
        context_text = "\n\n".join(context)

        system_prompt = """Evaluate the answer quality.

Assess:
1. Faithfulness: Is the answer grounded in the context? (0.0-1.0)
2. Relevance: Does it address the question? (0.0-1.0)
3. Completeness: Is it comprehensive? (0.0-1.0)

Return JSON with scores and brief explanations."""

        user_prompt = f"""Question: {question}

Answer: {answer}

Context: {context_text}

Evaluate:"""

        try:
            response = await self.client.chat.completions.create(
                model=self.chat_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.0,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content
            quality_metrics = json.loads(content)

            return quality_metrics

        except Exception as e:
            logger.error(f"Answer quality check failed: {e}")
            return {
                "faithfulness": 0.5,
                "relevance": 0.5,
                "completeness": 0.5,
                "error": str(e),
            }

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the LLM model being used.
        """
        return {
            "provider": "OpenAI",
            "embedding_model": self.embedding_model,
            "chat_model": self.chat_model,
            "temperature": self.temperature,
            "capabilities": [
                "embeddings",
                "entity_extraction",
                "relationship_extraction",
                "answer_generation",
                "streaming",
                "query_expansion",
                "quality_evaluation",
            ],
        }
