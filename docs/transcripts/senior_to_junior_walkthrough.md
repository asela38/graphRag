# Senior to Junior Engineer Walkthrough - GraphRAG Code Deep Dive

## Introduction

This transcript captures a conversation between Sarah (Senior Engineer) and Alex (Junior Engineer) as they walk through the GraphRAG codebase together. The conversation is designed to help junior developers understand not just the "what" and "how," but also the "why" behind implementation decisions.

**Participants**:
- **Sarah** (Senior): 8 years experience, architect of the GraphRAG system
- **Alex** (Junior): 1 year experience, new to RAG systems and graph databases

**Setting**: Pair programming session, walking through the codebase

---

## Part 1: Architecture Overview

**Alex**: Sarah, I've been looking at this GraphRAG project and I'm a bit overwhelmed. There are so many folders and files. Where do I even start?

**Sarah**: Great question! Let's start with the big picture. Open up the project root and let's look at the folder structure together.

**Alex**: Okay, I see `src/`, `docs/`, `tests/`... pretty standard.

**Sarah**: Right. Now, the `src/` folder follows a layered architecture pattern called Domain-Driven Design. Let's look inside:

```
src/
├── domain/              # Core business logic
├── application/         # Use cases
├── infrastructure/      # External dependencies
└── presentation/        # User interface
```

**Alex**: Why split it up like this? Wouldn't it be simpler to just have everything in one place?

**Sarah**: Think of it this way: What if tomorrow we want to replace Neo4j with a different graph database? Or swap OpenAI for Anthropic's Claude?

**Alex**: Oh, I guess we'd have to change code everywhere?

**Sarah**: Exactly! But with this architecture, we only change the `infrastructure/` layer. The `domain/` and `application/` layers don't even know Neo4j exists. They just know there's something that implements `IGraphRepository`.

**Alex**: So it's like... the domain is the "what we want to do" and infrastructure is the "how we actually do it"?

**Sarah**: Perfect! You got it. Let's dive into the domain layer first.

---

## Part 2: Domain Entities

**Sarah**: Open `src/domain/entities/document.py`. This is where we define what a Document *is* in our system.

**Alex** *(reading)*:

```python
@dataclass
class Document:
    id: str
    filename: Optional[str]
    content: str
    source_type: SourceType
    chunk_count: int
    created_at: datetime
    metadata: Dict[str, Any]
```

**Alex**: It's just a data class with some fields. What's special about this?

**Sarah**: Look closer. What do you see? No database code, no API calls, just pure domain concepts. This represents what a Document *is* in our business logic, not how it's stored or transmitted.

**Alex**: So this could work with any database?

**Sarah**: Exactly! Now, scroll down to the `get_display_name()` method.

```python
def get_display_name(self) -> str:
    """Get human-readable name"""
    if self.filename:
        return self.filename
    return f"Pasted text ({self.id[:8]}...)"
```

**Alex**: Oh, so if there's no filename (like for pasted text), it shows a truncated ID instead?

**Sarah**: Right. This is *business logic* - it belongs in the domain. Notice it has nothing to do with the UI framework (Streamlit). The domain just says "here's how to get a display name," and the UI can use it however it wants.

**Alex**: That makes sense. What about the `Entity` class?

**Sarah**: Open `entity.py`. This represents entities extracted from documents - like "Python" or "Machine Learning."

**Alex** *(reading)*:

```python
@dataclass
class Entity:
    id: str
    name: str
    entity_type: EntityType
    description: str
    embedding: Optional[List[float]]
    source_document_ids: List[str]
    confidence_score: float
```

**Alex**: Why is `embedding` optional?

**Sarah**: Good catch! When we first extract an entity from text, we might not have generated its embedding yet. So we create the entity first, then add the embedding later.

**Alex**: What's this `merge_with` method?

```python
def merge_with(self, other: 'Entity') -> 'Entity':
    """Merge two entities with the same name"""
    return Entity(
        id=self.id,
        name=self.name,
        # ... combines data from both entities
    )
```

**Sarah**: Great question! Imagine you process two different documents. Both mention "Python." You don't want two separate "Python" entities - you want one entity that knows it appeared in both documents. This method handles merging them.

**Alex**: So you take the best data from each?

**Sarah**: Exactly. We keep the higher confidence score, combine the source document lists, and merge descriptions. This is why it's in the domain layer - it's business logic about what it means to "merge entities."

---

## Part 3: Value Objects vs. Entities

**Alex**: I see there's also `value_objects.py`. What's the difference between a value object and an entity?

**Sarah**: Excellent question! Let's open `graph_triplet.py`:

```python
@dataclass(frozen=True)
class GraphTriplet:
    """Immutable value object representing entity-relation-entity triplet"""
    entity1: str
    relationship_type: str
    entity2: str
    context: str
    confidence: float
```

Notice the `frozen=True`? That makes it immutable.

**Alex**: Why frozen?

**Sarah**: Value objects are defined by their *values*, not their identity. Two GraphTriplets with the same entity1, relationship_type, and entity2 are considered equal - they're interchangeable.

Compare to Entity, which has an `id` field. Two entities can have the same name but different IDs - they're different entities.

**Alex**: So... value objects are compared by value, entities by identity?

**Sarah**: Perfect! Think of it like money: a $10 bill is interchangeable with any other $10 bill (value object). But your car is unique - even if two cars are identical models, they're different cars (entity).

**Alex**: That makes sense! So GraphTriplet is frozen because we don't care *which* triplet says "Python USED_FOR Machine Learning" - any triplet with those values is equivalent?

**Sarah**: Exactly! And because it's immutable, we can safely pass it around without worrying about someone changing it unexpectedly.

---

## Part 4: Repository Pattern (Anti-Corruption Layer)

**Alex**: Now I'm looking at `src/domain/repositories/document_repository.py`, and it's just... interfaces? No actual code?

```python
class IGraphRepository(ABC):
    @abstractmethod
    def save_document(self, document: Document) -> None:
        pass

    @abstractmethod
    def search_similar_chunks(
        self,
        embedding: List[float],
        top_k: int = 5
    ) -> List[Tuple[Chunk, float]]:
        pass
```

**Sarah**: This is called the Repository Pattern, and it's one of the most important patterns in DDD. It's an *interface* - a contract that says "any graph repository must implement these methods."

**Alex**: But where's the actual implementation?

**Sarah**: In the infrastructure layer! Open `src/infrastructure/graph_db/neo4j_repository.py`.

**Alex**: Oh! I see `class Neo4jGraphRepository(IGraphRepository):` - so this implements the interface?

**Sarah**: Exactly. The domain layer says "I need something that can save documents and search chunks." The infrastructure layer says "I can do that using Neo4j!"

**Alex**: Why not just use Neo4j directly in the domain?

**Sarah**: Two reasons. First, what if we want to test without Neo4j?

**Alex**: Oh, we could make a fake repository for testing!

**Sarah**: Exactly! Second, what if Neo4j releases a breaking API change? Or we want to switch to ArangoDB?

**Alex**: We only change the infrastructure layer, not the domain?

**Sarah**: You're getting it! This boundary between layers is called an "Anti-Corruption Layer" - it prevents external dependencies from corrupting our clean domain logic.

---

## Part 5: Infrastructure - Neo4j Repository

**Sarah**: Let's look at the actual Neo4j implementation. Scroll to `save_document`:

```python
def save_document(self, document: Document) -> None:
    with self.driver.session() as session:
        session.execute_write(
            self._save_document_tx,
            document
        )

def _save_document_tx(self, tx, document: Document):
    tx.run("""
        CREATE (d:Document {
            id: $id,
            filename: $filename,
            content: $content,
            created_at: datetime()
        })
    """, **document.dict())
```

**Alex**: What's this `execute_write` and `_save_document_tx` pattern?

**Sarah**: Great eye! Neo4j uses transactions for atomicity. `execute_write` starts a transaction, and if anything fails, it rolls back automatically.

**Alex**: Why separate `_save_document_tx` into its own method?

**Sarah**: Best practice for Neo4j. The session management (`with self.driver.session()`) should be separate from the transaction logic. Plus, we can reuse `_save_document_tx` if needed.

**Alex**: What's that `**document.dict()` doing?

**Sarah**: It unpacks the document's fields as named parameters. So if `document.id = "abc123"`, it becomes `id="abc123"` in the Cypher query. This prevents SQL injection-style attacks.

**Alex**: Oh, so we never use string interpolation for queries?

**Sarah**: Never! Always use parameters. This is a security best practice.

---

## Part 6: Vector Search Implementation

**Alex**: Now I'm looking at `search_similar_chunks`. There's this weird CALL statement:

```python
result = session.run("""
    CALL db.index.vector.queryNodes(
        'chunk_embeddings',
        $top_k,
        $embedding
    ) YIELD node AS chunk, score
    WHERE score >= $threshold
    RETURN chunk, score
    ORDER BY score DESC
""", top_k=top_k, embedding=embedding, threshold=threshold)
```

**Sarah**: That's Neo4j's vector search! `db.index.vector.queryNodes` searches the `chunk_embeddings` index for chunks with similar embedding vectors.

**Alex**: How does it know what "similar" means?

**Sarah**: Remember when we created the index? We specified `cosine` similarity. So it calculates the cosine similarity between the query embedding and each chunk's embedding.

**Alex**: And `YIELD node AS chunk, score` gives us the chunk and how similar it is?

**Sarah**: Exactly! The score is between 0 and 1, where 1 is identical. We filter out anything below our threshold (default 0.6).

**Alex**: Why order by score DESC?

**Sarah**: We want the most similar chunks first! If someone asks about "Python," we want chunks that heavily discuss Python at the top.

---

## Part 7: Application Services - Document Service

**Sarah**: Now let's look at how everything comes together. Open `src/application/services/document_service.py`.

**Alex** *(opening file)*: Wow, this is big. What's it doing?

**Sarah**: This orchestrates the entire document ingestion pipeline. Let's trace through `process_document`:

```python
async def process_document(
    self,
    file_bytes: bytes,
    filename: str,
    source_type: SourceType
) -> Document:
    # 1. Extract text
    text = await self._extract_text(file_bytes, source_type)

    # 2. Chunk text
    chunks = self._chunk_text(text)

    # 3. Generate embeddings (parallel)
    chunk_embeddings = await asyncio.gather(*[
        self.embedding_service.generate_embedding(chunk.content)
        for chunk in chunks
    ])

    # 4. Extract entities (parallel per chunk)
    entity_triplets = await asyncio.gather(*[
        self.entity_extractor.extract_from_text(chunk.content)
        for chunk in chunks
    ])

    # 5. Save to graph
    await self._save_to_graph(...)
```

**Alex**: Why is it `async`?

**Sarah**: Because we make lots of API calls (OpenAI for embeddings and entity extraction). Async lets us do things in parallel without blocking.

**Alex**: What's `asyncio.gather` doing?

**Sarah**: It runs multiple async operations in parallel! Instead of:
```python
# Slow way - one at a time
emb1 = await generate_embedding(chunk1)
emb2 = await generate_embedding(chunk2)
emb3 = await generate_embedding(chunk3)
```

We do:
```python
# Fast way - all at once
embeddings = await asyncio.gather(
    generate_embedding(chunk1),
    generate_embedding(chunk2),
    generate_embedding(chunk3)
)
```

**Alex**: So if each embedding takes 200ms, three chunks takes 200ms total instead of 600ms?

**Sarah**: Exactly! Huge time savings when processing large documents.

---

## Part 8: Entity Extraction

**Alex**: This `entity_extractor.extract_from_text(chunk.content)` - what's that doing?

**Sarah**: Open `src/infrastructure/llm/entity_extractor.py`. This uses GPT-4 to extract entities and relationships from text.

**Alex** *(looking at code)*:

```python
ENTITY_EXTRACTION_PROMPT = """
You are an expert knowledge graph builder. Extract entities and relationships.

Text: {text}

Return JSON:
{{
  "entities": [
    {{"name": "Python", "type": "TECHNOLOGY", "description": "..."}}
  ],
  "relationships": [
    {{"entity1": "Python", "relationship_type": "USED_FOR", "entity2": "ML"}}
  ]
}}
"""
```

**Alex**: So we just... ask GPT-4 nicely to extract entities?

**Sarah**: *(laughs)* Pretty much! But notice a few things. First, we're very specific about the output format (JSON). Second, we give examples of entity types. Third, we set `temperature=0.0` for consistency.

**Alex**: Why zero temperature?

**Sarah**: Temperature controls randomness. For creative writing, you want higher temperature (0.7-1.0). But for structured extraction, you want deterministic, consistent results - so temperature=0.

**Alex**: What if GPT-4 returns invalid JSON?

**Sarah**: Good question! Scroll down:

```python
try:
    result = json.loads(response.choices[0].message.content)
    return self._parse_extraction_result(result)
except json.JSONDecodeError:
    logger.error("Failed to parse entity extraction response")
    return []
```

We catch the error and return an empty list. In production, you might retry or use a fallback.

**Alex**: Should we always use error handling like this?

**Sarah**: For external API calls? Absolutely. Networks fail, APIs have bugs, LLMs occasionally produce invalid output. Always assume things can go wrong.

---

## Part 9: LangGraph Workflow

**Alex**: Now I'm looking at `src/infrastructure/workflows/graphrag_workflow.py` and there's this `StateGraph` thing. What is that?

**Sarah**: LangGraph! It's a framework for building stateful workflows. Let's look at the state definition:

```python
class GraphRAGState(TypedDict):
    question: str
    chat_history: list
    extracted_entities: list
    vector_results: list
    graph_results: list
    merged_context: str
    response: str
```

**Alex**: So this is like... a dictionary that gets passed through the workflow?

**Sarah**: Exactly! Each step (or "node") receives the state, does some work, and returns updates to the state. The next node gets the updated state.

**Alex**: Why not just use regular function calls?

**Sarah**: Great question. Watch what happens when we define the workflow:

```python
workflow = StateGraph(GraphRAGState)

workflow.add_node("router", router_node)
workflow.add_node("entity_extractor", entity_extractor_node)
workflow.add_node("graph_retriever", graph_retriever_node)
workflow.add_node("vector_retriever", vector_retriever_node)

workflow.add_conditional_edges(
    "router",
    route_decision,
    {
        "complex": "entity_extractor",
        "simple": "vector_retriever"
    }
)
```

**Alex**: Oh! So the router can send simple questions directly to vector search, but complex questions go through entity extraction first?

**Sarah**: Exactly! And you couldn't easily do that with regular function calls. LangGraph handles the routing logic, state management, and even supports cool features like checkpointing (saving state to resume later).

---

## Part 10: Router Node Implementation

**Sarah**: Let's look at what a node actually does. Open the `router_node`:

```python
def router_node(state: GraphRAGState) -> GraphRAGState:
    question = state["question"]

    # Classify query complexity
    complexity = classify_query_complexity(question)

    # Determine route
    if complexity == "simple":
        route = "vector_only"
    elif complexity == "multi_hop":
        route = "graph_enhanced"
    else:
        route = "hybrid"

    return {
        "query_complexity": complexity,
        "route": route
    }
```

**Alex**: So it takes the state, does some work, and returns a dict with updates?

**Sarah**: Exactly! The returned dict gets merged into the state. So after this node, `state["query_complexity"]` and `state["route"]` are set.

**Alex**: What's `classify_query_complexity` doing?

**Sarah**: It uses an LLM to classify the question:

```python
def classify_query_complexity(question: str) -> str:
    prompt = f"""
    Classify this question as:
    - "simple": Single fact lookup
    - "complex": Requires synthesis
    - "multi_hop": Requires reasoning across relationships

    Question: {question}
    Return ONLY the classification.
    """

    response = llm.invoke(prompt)
    return response.content.strip().lower()
```

**Alex**: So we use AI to decide how to use AI?

**Sarah**: *(laughs)* Yes! This is called "meta-reasoning" or "routing." Simple questions don't need the full graph search - just vector similarity is fine. But "How are X and Y related?" definitely needs graph traversal.

**Alex**: Doesn't this add latency?

**Sarah**: A bit (100-200ms), but it saves time overall. Graph traversal on a simple question would be slower, so routing actually speeds things up on average.

---

## Part 11: Hybrid Retrieval

**Alex**: I see there are separate `graph_retriever_node` and `vector_retriever_node`. Can they run in parallel?

**Sarah**: Yes! Look at the workflow edges:

```python
workflow.add_edge("entity_extractor", "graph_retriever")
workflow.add_edge("entity_extractor", "vector_retriever")
```

Both receive the same state after entity extraction. They run in parallel, each updating different parts of the state (`graph_results` and `vector_results`).

**Alex**: How do we combine the results?

**Sarah**: In the `context_organizer_node`:

```python
def context_organizer_node(state: GraphRAGState) -> GraphRAGState:
    vector_results = state.get("vector_results", [])
    graph_results = state.get("graph_results", [])

    # Reciprocal Rank Fusion
    all_results = []
    for i, result in enumerate(vector_results):
        rrf_score = 1 / (60 + i + 1)
        all_results.append({**result, "rrf_score": rrf_score})

    for i, result in enumerate(graph_results):
        rrf_score = 1 / (60 + i + 1)
        all_results.append({**result, "rrf_score": rrf_score})

    # Merge duplicates and sort
    merged = merge_and_rank(all_results)

    return {
        "merged_context": build_context_string(merged),
        "source_ids": [r["id"] for r in merged]
    }
```

**Alex**: What's this RRF thing?

**Sarah**: Reciprocal Rank Fusion - a way to combine ranked lists. The formula `1 / (60 + rank)` gives higher scores to top-ranked results.

Think about it: The #1 result from vector search gets score `1/61 = 0.0164`. The #10 result gets `1/70 = 0.0143`. Top results get higher scores.

**Alex**: Why 60?

**Sarah**: It's a constant from research. You could tune it, but 60 works well in practice. The key insight is that it's rank-based, not score-based, so it doesn't matter if vector search scores are 0-1 and graph scores are 0-100 - ranks are comparable.

**Alex**: Clever!

---

## Part 12: Response Generation

**Alex**: Finally, the `generator_node` - this actually creates the answer?

**Sarah**: Yep! Let's look:

```python
async def generator_node(state: GraphRAGState):
    question = state["question"]
    context = state["merged_context"]
    chat_history = state.get("chat_history", [])

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *chat_history[-5:],  # Last 5 messages
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}
    ]

    stream = await openai_client.chat.completions.create(
        model="gpt-4-turbo",
        messages=messages,
        temperature=0.7,
        stream=True
    )

    response_chunks = []
    async for chunk in stream:
        if chunk.choices[0].delta.content:
            content = chunk.choices[0].delta.content
            response_chunks.append(content)
            yield {"response_chunk": content}

    yield {"response": "".join(response_chunks)}
```

**Alex**: Why streaming?

**Sarah**: User experience! Instead of waiting 3 seconds for the full response, the user sees text appear immediately as it's generated. Like ChatGPT's typing effect.

**Alex**: What's `*chat_history[-5:]` doing?

**Sarah**: The `*` unpacks the list. So if chat_history is `[msg1, msg2, msg3]`, then `*chat_history` becomes `msg1, msg2, msg3` in the list. We only take the last 5 messages to avoid exceeding the context window.

**Alex**: Why only 5?

**Sarah**: Token limits! GPT-4 has a context window (say, 8K tokens). If we include the entire conversation history, we might run out of space for the context and response. 5 messages is usually enough for conversation continuity without using too many tokens.

---

## Part 13: UI Layer - Streamlit

**Alex**: Last piece - the UI. I see `src/presentation/ui/app.py`. Is Streamlit hard to learn?

**Sarah**: Not at all! Streamlit is designed to be simple. Look at the chat interface:

```python
# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            with st.expander("Sources"):
                for source_id in message["sources"]:
                    st.caption(f"• {source_id}")

# Chat input
if prompt := st.chat_input("Ask a question..."):
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Stream response
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        for chunk in chat_service.send_message_stream(prompt):
            if hasattr(chunk, "content"):
                # Final message
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": full_response,
                    "sources": chunk.sources
                })
            else:
                # Streaming chunk
                full_response += chunk
                message_placeholder.markdown(full_response + "▌")
```

**Alex**: What's `st.session_state`?

**Sarah**: Streamlit's way of maintaining state across reruns. Every time the user interacts (clicks a button, types input), Streamlit reruns the entire script. `session_state` persists data between reruns.

**Alex**: So `messages` is a list that grows as the conversation continues?

**Sarah**: Exactly! And we display all messages each time. The new message appears because we appended it to the list.

**Alex**: What's the `▌` doing?

**Sarah**: That's a cursor effect! While streaming, we show `full_response + "▌"` which adds a blinking cursor at the end. When done, we remove it and show the final response.

**Alex**: Nice touch!

---

## Part 14: Testing Strategy

**Alex**: How do we test all this? There are so many moving parts.

**Sarah**: Great question. We use different levels of testing. Open `tests/unit/test_document_service.py`:

```python
@pytest.mark.asyncio
async def test_process_document():
    # Arrange - create mocks
    mock_graph_repo = Mock(spec=IGraphRepository)
    mock_embedding_service = Mock(spec=IEmbeddingService)
    mock_entity_extractor = Mock(spec=IEntityExtractor)

    service = DocumentService(
        graph_repo=mock_graph_repo,
        embedding_service=mock_embedding_service,
        entity_extractor=mock_entity_extractor
    )

    # Act
    document = await service.process_document(
        file_bytes=b"test content",
        filename="test.txt",
        source_type=SourceType.TEXT_FILE
    )

    # Assert
    assert document.id is not None
    assert document.chunk_count > 0
    mock_graph_repo.save_document.assert_called_once()
```

**Alex**: What are these `Mock` objects?

**Sarah**: Mocks are fake implementations for testing. Instead of actually calling OpenAI's API (which costs money and is slow), we use a mock that pretends to be the embedding service.

**Alex**: So we can test the DocumentService logic without external dependencies?

**Sarah**: Exactly! This is why the repository pattern is so valuable. The domain and application layers don't know if they're talking to the real Neo4j or a mock - they just call the interface methods.

**Alex**: What about integration tests?

**Sarah**: For those, we use a real test database:

```python
@pytest.fixture
def neo4j_test_db():
    driver = GraphDatabase.driver("bolt://localhost:7687", ...)

    # Setup - clear database
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")

    yield driver

    # Teardown - clear database
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")

@pytest.mark.integration
async def test_full_pipeline(neo4j_test_db):
    repo = Neo4jGraphRepository(driver=neo4j_test_db)
    # ... test with real database
```

**Alex**: So unit tests use mocks, integration tests use real components?

**Sarah**: Exactly! Unit tests are fast and isolated. Integration tests are slower but test real interactions.

---

## Part 15: Error Handling Best Practices

**Alex**: I notice there's a lot of `try/except` blocks. Is that necessary?

**Sarah**: Absolutely! Look at this example from the entity extractor:

```python
try:
    response = await openai_client.chat.completions.create(...)
    result = json.loads(response.choices[0].message.content)
    return self._parse_extraction_result(result)
except json.JSONDecodeError as e:
    logger.error(f"Failed to parse entity extraction: {e}")
    return []
except openai.RateLimitError as e:
    logger.warning(f"Rate limit hit, retrying: {e}")
    await asyncio.sleep(5)
    return await self.extract_from_text(text)  # Retry
except Exception as e:
    logger.error(f"Unexpected error in entity extraction: {e}", exc_info=True)
    return []
```

**Alex**: Why catch specific exceptions like `RateLimitError`?

**Sarah**: Different errors need different handling. Rate limits? Wait and retry. Invalid JSON? Log and continue. Network error? Maybe retry with exponential backoff.

**Alex**: What's `exc_info=True`?

**Sarah**: It logs the full stack trace, making debugging much easier. You can see exactly where the error occurred.

**Alex**: Should I always catch `Exception` like that?

**Sarah**: At the boundaries (API calls, database operations), yes. But not everywhere - you don't want to hide bugs. Catch specific exceptions you know how to handle, and let unexpected errors bubble up so you're aware of them.

---

## Part 16: Performance Optimization Tips

**Alex**: This all seems pretty complex. How do we keep it fast?

**Sarah**: Great question! Let me show you a few key optimizations. First, caching:

```python
from functools import lru_cache
from cachetools import TTLCache

embedding_cache = TTLCache(maxsize=1000, ttl=3600)  # 1 hour TTL

async def generate_embedding_cached(text: str):
    cache_key = hashlib.md5(text.encode()).hexdigest()

    if cache_key in embedding_cache:
        return embedding_cache[cache_key]

    embedding = await embedding_service.generate_embedding(text)
    embedding_cache[cache_key] = embedding
    return embedding
```

**Alex**: So if we've already embedded "What is Python?", we don't call OpenAI again?

**Sarah**: Exactly! Embeddings don't change, so we can cache them. This saves money and time.

**Alex**: What about database queries?

**Sarah**: Connection pooling is crucial:

```python
driver = GraphDatabase.driver(
    "bolt://localhost:7687",
    auth=("neo4j", "password"),
    max_connection_pool_size=50,
    connection_acquisition_timeout=60
)
```

This reuses connections instead of creating new ones for each query. Much faster!

**Alex**: Any other tips?

**Sarah**: Batching! Instead of inserting chunks one-by-one:

```python
# Slow
for chunk in chunks:
    session.run("CREATE (c:Chunk {id: $id, ...})", id=chunk.id)

# Fast
session.run("""
    UNWIND $chunks AS chunk_data
    CREATE (c:Chunk {id: chunk_data.id, content: chunk_data.content})
""", chunks=[{"id": c.id, "content": c.content} for c in chunks])
```

**Alex**: That makes sense - one query instead of many.

**Sarah**: And always use indexes! Without indexes, Neo4j has to scan every node. With indexes, lookups are instant.

---

## Conclusion

**Alex**: Wow, that was a lot! But I feel like I understand the system now.

**Sarah**: You've got the fundamentals. Remember:
1. **Layers**: Domain (what), Application (orchestration), Infrastructure (how), Presentation (UI)
2. **Interfaces**: IGraphRepository, ILLMService - abstract dependencies
3. **Async**: Use it for parallel operations (embeddings, retrieval)
4. **Error handling**: Catch specific exceptions at boundaries
5. **Testing**: Unit tests with mocks, integration tests with real components
6. **Performance**: Cache, batch, pool connections, use indexes

**Alex**: What should I focus on learning next?

**Sarah**: I'd suggest:
1. Try modifying the entity extraction prompt - see how it affects quality
2. Experiment with retrieval parameters (top_k, threshold)
3. Add a new entity type
4. Write some unit tests for a component you're interested in

**Alex**: Thanks Sarah! This really helped.

**Sarah**: Anytime! Remember, the best way to learn is to get your hands dirty with the code. Don't be afraid to break things - that's what test databases are for!

---

## Key Takeaways

**For Junior Developers**:

1. **Architecture matters**: Clean separation of concerns makes code easier to understand and modify
2. **Interfaces enable flexibility**: Repository pattern lets you swap implementations without changing business logic
3. **Async is powerful**: Parallel operations save significant time
4. **Always handle errors**: External APIs and databases can fail
5. **Test at multiple levels**: Unit tests for logic, integration tests for components
6. **Performance comes from smart patterns**: Caching, batching, indexing, connection pooling

**Code Patterns to Remember**:

- Repository pattern for data access
- Dependency injection for flexibility
- Async/await for parallelism
- Specific exception handling
- Mocks for unit testing
- LRU/TTL caching
- Batch operations for databases
- Parameter binding for security

---

**Document Version**: 1.0
**Last Updated**: 2025-12-07
**Participants**: Senior Engineer (Sarah), Junior Engineer (Alex)
**Reading Time**: ~45 minutes
