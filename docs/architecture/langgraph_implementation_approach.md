# LangGraph Implementation Approach for GraphRAG

## 1. Overview

This document outlines the implementation strategy for using LangGraph to orchestrate the GraphRAG workflow. LangGraph provides a stateful, graph-based framework for building complex LLM agent workflows with cycles, conditional logic, and persistent state.

## 2. Why LangGraph?

### 2.1 Key Advantages

**Stateful Workflows**:
- Persistent state across workflow steps
- Memory of previous decisions and context
- Ability to handle complex, multi-turn interactions

**Graph-Based Orchestration**:
- Define workflows as directed graphs
- Conditional routing based on state
- Support for cycles and loops
- Parallel execution of independent nodes

**Integration with LangChain**:
- Seamless use of LangChain components
- Access to LLM providers (OpenAI, Anthropic, etc.)
- Reuse of retrieval and generation patterns
- Built-in tool calling support

**Production-Ready Features**:
- Checkpointing for resume capability
- Error handling and recovery
- Streaming support for UX
- Observable execution traces

### 2.2 Comparison with Alternatives

| Feature | LangGraph | Raw LangChain | Custom Orchestration |
|---------|-----------|---------------|----------------------|
| Workflow State | Built-in | Manual | Custom implementation |
| Conditional Logic | Native graphs | If/else | Custom |
| Cycles/Loops | Supported | Complex | Custom |
| Streaming | Built-in | Partial | Custom |
| Visualization | Graph viewer | None | Custom |
| Checkpointing | Built-in | None | Custom |

**Decision**: LangGraph provides the right abstraction level for complex GraphRAG workflows without requiring extensive custom orchestration code.

## 3. Core Concepts

### 3.1 State Graph Architecture

LangGraph workflows are defined as state graphs:

```python
from langgraph.graph import StateGraph, END
from typing import TypedDict, Annotated, Sequence

# Define the state schema
class GraphRAGState(TypedDict):
    """State that flows through the workflow"""
    # Input
    question: str
    chat_history: Sequence[dict]

    # Intermediate state
    extracted_entities: list[str]
    query_complexity: str  # "simple", "complex", "multi_hop"
    route: str  # "vector_only", "graph_enhanced", "hybrid"

    # Retrieved context
    vector_results: list[dict]
    graph_results: list[dict]
    keyword_results: list[dict]
    merged_context: str
    source_ids: list[str]

    # Output
    response: str
    error: str | None
```

### 3.2 Node Functions

Each node is a Python function that takes state and returns updates:

```python
def router_node(state: GraphRAGState) -> GraphRAGState:
    """
    Determines query type and routing strategy
    """
    question = state["question"]

    # Use LLM to classify query
    complexity = classify_query_complexity(question)
    route = determine_route(question, complexity)

    return {
        "query_complexity": complexity,
        "route": route
    }
```

### 3.3 Conditional Edges

Edges can have conditions to determine the next node:

```python
def route_query(state: GraphRAGState) -> str:
    """
    Conditional edge function determining next node
    """
    route = state.get("route", "vector_only")

    if route == "vector_only":
        return "vector_retriever"
    elif route == "graph_enhanced":
        return "entity_extractor"
    elif route == "hybrid":
        return "parallel_retrieval"
    else:
        return "error_handler"
```

## 4. GraphRAG Workflow Design

### 4.1 Workflow Graph Structure

```
          START
            │
            ▼
      ┌──────────┐
      │  ROUTER  │
      └────┬─────┘
           │
     ┌─────┴──────────┐
     │  Is Complex?   │
     └─┬──────────┬───┘
  Yes  │          │ No
       │          │
       ▼          ▼
  ┌─────────┐  Skip
  │DECOMPOSE│  decomposition
  └────┬────┘
       │
       ▼
  ┌────────────────┐
  │ENTITY EXTRACTOR│
  └────┬───────────┘
       │
  ┌────┴─────────┐
  │              │
  ▼              ▼
┌──────────┐  ┌──────────┐
│  GRAPH   │  │  VECTOR  │
│RETRIEVER │  │RETRIEVER │
└────┬─────┘  └────┬─────┘
     │             │
     └──────┬──────┘
            ▼
    ┌──────────────┐
    │   ORGANIZER  │
    └──────┬───────┘
           │
           ▼
    ┌──────────────┐
    │   GENERATOR  │
    └──────┬───────┘
           │
           ▼
          END
```

### 4.2 Workflow Implementation

```python
from langgraph.graph import StateGraph, END

def create_graphrag_workflow():
    """
    Creates the GraphRAG workflow graph
    """
    # Initialize the graph
    workflow = StateGraph(GraphRAGState)

    # Add nodes
    workflow.add_node("router", router_node)
    workflow.add_node("decomposer", decomposer_node)
    workflow.add_node("entity_extractor", entity_extractor_node)
    workflow.add_node("graph_retriever", graph_retriever_node)
    workflow.add_node("vector_retriever", vector_retriever_node)
    workflow.add_node("keyword_retriever", keyword_retriever_node)
    workflow.add_node("context_organizer", context_organizer_node)
    workflow.add_node("generator", generator_node)

    # Define the flow
    workflow.set_entry_point("router")

    # Router decides next step
    workflow.add_conditional_edges(
        "router",
        route_after_classification,
        {
            "decompose": "decomposer",
            "direct_extract": "entity_extractor",
            "simple_vector": "vector_retriever"
        }
    )

    # After decomposition, extract entities
    workflow.add_edge("decomposer", "entity_extractor")

    # After entity extraction, parallel retrieval
    workflow.add_edge("entity_extractor", "graph_retriever")
    workflow.add_edge("entity_extractor", "vector_retriever")

    # Simple vector queries skip to vector retriever
    workflow.add_edge("vector_retriever", "context_organizer")

    # Graph retriever goes to organizer
    workflow.add_edge("graph_retriever", "context_organizer")

    # Organizer merges all results and goes to generator
    workflow.add_edge("context_organizer", "generator")

    # Generator produces final response
    workflow.add_edge("generator", END)

    # Compile the graph
    app = workflow.compile()

    return app
```

## 5. Node Implementation Details

### 5.1 Router Node

```python
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4", temperature=0)

def router_node(state: GraphRAGState) -> GraphRAGState:
    """
    Classifies query and determines routing strategy
    """
    question = state["question"]

    # Use LLM to classify query complexity
    classification_prompt = f"""
    Analyze this question and classify its complexity:

    Question: {question}

    Classify as:
    - "simple": Single fact lookup, no reasoning required
    - "complex": Requires synthesis of multiple pieces of information
    - "multi_hop": Requires reasoning across relationships

    Return ONLY the classification word.
    """

    complexity = llm.invoke(classification_prompt).content.strip().lower()

    # Determine routing based on complexity and keywords
    has_entities = check_for_entity_keywords(question)

    if complexity == "simple" and not has_entities:
        route = "vector_only"
    elif complexity == "multi_hop" or has_entities:
        route = "graph_enhanced"
    else:
        route = "hybrid"

    return {
        "query_complexity": complexity,
        "route": route
    }

def route_after_classification(state: GraphRAGState) -> str:
    """
    Conditional edge: determines next node after routing
    """
    route = state["route"]
    complexity = state["query_complexity"]

    if route == "vector_only":
        return "simple_vector"
    elif complexity == "complex" or complexity == "multi_hop":
        return "decompose"
    else:
        return "direct_extract"
```

### 5.2 Decomposer Node

```python
def decomposer_node(state: GraphRAGState) -> GraphRAGState:
    """
    Breaks complex questions into sub-queries
    """
    question = state["question"]

    decomposition_prompt = f"""
    Break down this complex question into simpler sub-questions:

    Question: {question}

    Return a JSON list of sub-questions:
    {{"sub_questions": ["question1", "question2", ...]}}
    """

    response = llm.invoke(decomposition_prompt)
    sub_questions = json.loads(response.content)["sub_questions"]

    # Store sub-questions in state
    return {
        "sub_questions": sub_questions,
        "question": " ".join(sub_questions)  # Merge for retrieval
    }
```

### 5.3 Entity Extractor Node

```python
def entity_extractor_node(state: GraphRAGState) -> GraphRAGState:
    """
    Extracts entities mentioned in the query
    """
    question = state["question"]

    extraction_prompt = f"""
    Extract named entities from this question:

    Question: {question}

    Return a JSON list of entity names:
    {{"entities": ["entity1", "entity2", ...]}}
    """

    response = llm.invoke(extraction_prompt)
    entities = json.loads(response.content)["entities"]

    return {
        "extracted_entities": entities
    }
```

### 5.4 Graph Retriever Node

```python
def graph_retriever_node(state: GraphRAGState) -> GraphRAGState:
    """
    Retrieves context by traversing the knowledge graph
    """
    entities = state["extracted_entities"]

    if not entities:
        return {"graph_results": []}

    # Use Neo4j repository to traverse graph
    graph_repo = get_graph_repository()

    results = []
    for entity in entities:
        # Find entity and its neighbors
        paths = graph_repo.traverse_graph(
            entity_names=[entity],
            max_depth=2,
            limit=10
        )
        results.extend(paths)

    # Convert graph paths to context
    graph_context = []
    for path in results:
        context_item = {
            "content": format_graph_path(path),
            "source_type": "graph",
            "entities": path.entities,
            "relevance": path.relevance_score
        }
        graph_context.append(context_item)

    return {
        "graph_results": graph_context
    }
```

### 5.5 Vector Retriever Node

```python
def vector_retriever_node(state: GraphRAGState) -> GraphRAGState:
    """
    Retrieves context using vector similarity search
    """
    question = state["question"]

    # Generate query embedding
    embedding_service = get_embedding_service()
    query_embedding = embedding_service.generate_embedding(question)

    # Search Neo4j vector index
    graph_repo = get_graph_repository()
    results = graph_repo.search_similar_chunks(
        query_embedding=query_embedding.vector,
        top_k=5,
        similarity_threshold=0.6
    )

    # Format results
    vector_context = []
    for chunk, score in results:
        context_item = {
            "content": chunk.content,
            "source_type": "vector",
            "chunk_id": chunk.id,
            "relevance": score
        }
        vector_context.append(context_item)

    return {
        "vector_results": vector_context
    }
```

### 5.6 Context Organizer Node

```python
def context_organizer_node(state: GraphRAGState) -> GraphRAGState:
    """
    Merges and ranks context from multiple sources
    """
    vector_results = state.get("vector_results", [])
    graph_results = state.get("graph_results", [])

    # Reciprocal Rank Fusion
    all_results = []

    # Add vector results with RRF score
    for i, item in enumerate(vector_results):
        all_results.append({
            **item,
            "rrf_score": 1 / (60 + i + 1)  # RRF formula
        })

    # Add graph results with RRF score
    for i, item in enumerate(graph_results):
        all_results.append({
            **item,
            "rrf_score": 1 / (60 + i + 1)
        })

    # Combine scores for duplicates and sort
    merged = merge_and_rank(all_results)

    # Limit to top results
    top_results = merged[:10]

    # Build context string
    context_parts = []
    source_ids = set()

    for i, result in enumerate(top_results, 1):
        context_parts.append(f"[Source {i}] (Relevance: {result['relevance']:.2%})")
        context_parts.append(result["content"])
        context_parts.append("")  # Empty line

        if "chunk_id" in result:
            source_ids.add(result["chunk_id"])

    merged_context = "\n".join(context_parts)

    return {
        "merged_context": merged_context,
        "source_ids": list(source_ids)
    }

def merge_and_rank(results: list[dict]) -> list[dict]:
    """
    Merge duplicate content and rank by combined score
    """
    content_map = {}

    for result in results:
        content = result["content"]
        if content in content_map:
            # Average the scores for duplicates
            content_map[content]["rrf_score"] += result["rrf_score"]
            content_map[content]["relevance"] = max(
                content_map[content]["relevance"],
                result["relevance"]
            )
        else:
            content_map[content] = result

    # Sort by combined RRF score
    sorted_results = sorted(
        content_map.values(),
        key=lambda x: x["rrf_score"],
        reverse=True
    )

    return sorted_results
```

### 5.7 Generator Node

```python
def generator_node(state: GraphRAGState) -> GraphRAGState:
    """
    Generates final response using LLM with retrieved context
    """
    question = state["question"]
    merged_context = state.get("merged_context", "")
    chat_history = state.get("chat_history", [])

    # Build augmented prompt
    system_prompt = """
You are a knowledgeable assistant with access to a comprehensive knowledge graph.
Use the provided context to answer questions accurately and cite sources.

If the context doesn't contain enough information, acknowledge the limitations.
"""

    messages = [
        {"role": "system", "content": system_prompt}
    ]

    # Add chat history (last 5 messages)
    for msg in chat_history[-5:]:
        messages.append(msg)

    # Add context and question
    if merged_context:
        user_content = f"""
Context from Knowledge Graph:
{merged_context}

Question: {question}
"""
    else:
        user_content = f"Question: {question}"

    messages.append({"role": "user", "content": user_content})

    # Generate response
    llm = ChatOpenAI(model="gpt-4-turbo", temperature=0.7)
    response = llm.invoke(messages)

    return {
        "response": response.content
    }
```

## 6. Streaming Support

### 6.1 Streaming Nodes

LangGraph supports streaming responses:

```python
async def generator_node_stream(state: GraphRAGState):
    """
    Streaming version of generator node
    """
    question = state["question"]
    merged_context = state["merged_context"]

    messages = build_messages(question, merged_context, state["chat_history"])

    llm = ChatOpenAI(model="gpt-4-turbo", temperature=0.7, streaming=True)

    response_chunks = []
    async for chunk in llm.astream(messages):
        content = chunk.content
        response_chunks.append(content)
        yield {
            "response_chunk": content
        }

    # Final state update with complete response
    yield {
        "response": "".join(response_chunks)
    }
```

### 6.2 Usage in Application

```python
async def query_with_streaming(question: str, chat_history: list):
    """
    Execute GraphRAG workflow with streaming
    """
    app = create_graphrag_workflow()

    initial_state = {
        "question": question,
        "chat_history": chat_history
    }

    async for chunk in app.astream(initial_state):
        if "response_chunk" in chunk:
            yield chunk["response_chunk"]

    # Final result
    final_state = await app.ainvoke(initial_state)
    return final_state
```

## 7. Error Handling

### 7.1 Error Node

```python
def error_handler_node(state: GraphRAGState) -> GraphRAGState:
    """
    Handles errors during workflow execution
    """
    error = state.get("error")

    if error:
        return {
            "response": f"I encountered an error: {error}. Please try rephrasing your question.",
            "error": None  # Clear error after handling
        }

    return state
```

### 7.2 Try-Catch in Nodes

```python
def safe_node_wrapper(node_func):
    """
    Decorator to add error handling to nodes
    """
    def wrapped(state: GraphRAGState) -> GraphRAGState:
        try:
            return node_func(state)
        except Exception as e:
            logger.error(f"Error in {node_func.__name__}: {str(e)}", exc_info=True)
            return {
                "error": str(e)
            }

    return wrapped

# Usage
@safe_node_wrapper
def entity_extractor_node(state: GraphRAGState) -> GraphRAGState:
    # ... implementation
    pass
```

## 8. Checkpointing & Persistence

### 8.1 Memory Checkpointer

```python
from langgraph.checkpoint.memory import MemorySaver

# Create workflow with checkpointing
memory = MemorySaver()
app = workflow.compile(checkpointer=memory)

# Execute with thread ID for persistence
config = {"configurable": {"thread_id": "user_123_session_456"}}
result = app.invoke(initial_state, config=config)

# Resume from checkpoint
resumed_result = app.invoke({"question": "Follow-up question"}, config=config)
```

### 8.2 Database Checkpointer (Production)

```python
from langgraph.checkpoint.postgres import PostgresSaver

# Use PostgreSQL for persistent checkpoints
checkpointer = PostgresSaver(connection_string="postgresql://...")
app = workflow.compile(checkpointer=checkpointer)
```

## 9. Observability

### 9.1 Execution Traces

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("graphrag.workflow")

def logged_node(node_name: str):
    """
    Decorator to log node execution
    """
    def decorator(func):
        def wrapped(state: GraphRAGState) -> GraphRAGState:
            logger.info(f"Entering node: {node_name}")
            logger.debug(f"State: {state}")

            result = func(state)

            logger.info(f"Exiting node: {node_name}")
            logger.debug(f"Result: {result}")

            return result
        return wrapped
    return decorator

@logged_node("router")
def router_node(state: GraphRAGState) -> GraphRAGState:
    # ... implementation
    pass
```

### 9.2 Visualization

LangGraph provides built-in visualization:

```python
from IPython.display import display, Image

# Visualize the workflow graph
display(Image(app.get_graph().draw_mermaid_png()))
```

## 10. Testing Strategy

### 10.1 Unit Testing Nodes

```python
def test_router_node():
    """Test router node in isolation"""
    state = {
        "question": "What is the relationship between X and Y?",
        "chat_history": []
    }

    result = router_node(state)

    assert "route" in result
    assert "query_complexity" in result
    assert result["route"] in ["vector_only", "graph_enhanced", "hybrid"]
```

### 10.2 Integration Testing Workflow

```python
@pytest.mark.asyncio
async def test_complete_workflow():
    """Test complete GraphRAG workflow"""
    app = create_graphrag_workflow()

    initial_state = {
        "question": "How are concepts A and B related?",
        "chat_history": []
    }

    result = await app.ainvoke(initial_state)

    assert "response" in result
    assert "source_ids" in result
    assert len(result["response"]) > 0
```

## 11. Performance Optimization

### 11.1 Parallel Node Execution

```python
from langgraph.graph import Send

def parallel_retrieval(state: GraphRAGState):
    """
    Fan out to multiple retrieval strategies in parallel
    """
    return [
        Send("graph_retriever", state),
        Send("vector_retriever", state),
        Send("keyword_retriever", state),
    ]

# Configure in workflow
workflow.add_conditional_edges(
    "entity_extractor",
    parallel_retrieval
)
```

### 11.2 Caching

```python
from functools import lru_cache

@lru_cache(maxsize=100)
def classify_query_complexity(question: str) -> str:
    """Cache query classifications"""
    # ... LLM call
    pass
```

## 12. Production Deployment

### 12.1 API Endpoint

```python
from fastapi import FastAPI
from pydantic import BaseModel

app_fastapi = FastAPI()
graphrag_workflow = create_graphrag_workflow()

class QueryRequest(BaseModel):
    question: str
    chat_history: list[dict] = []
    user_id: str

@app_fastapi.post("/query")
async def query_endpoint(request: QueryRequest):
    """
    GraphRAG query endpoint
    """
    config = {"configurable": {"thread_id": f"user_{request.user_id}"}}

    result = await graphrag_workflow.ainvoke(
        {
            "question": request.question,
            "chat_history": request.chat_history
        },
        config=config
    )

    return {
        "response": result["response"],
        "source_ids": result.get("source_ids", [])
    }
```

### 12.2 Async Execution

```python
import asyncio

async def execute_workflow_async(question: str):
    """
    Execute workflow asynchronously for better performance
    """
    app = create_graphrag_workflow()

    result = await app.ainvoke({
        "question": question,
        "chat_history": []
    })

    return result
```

## 13. Best Practices

### 13.1 State Management

- Keep state minimal (only what's needed)
- Use TypedDict for type safety
- Clear intermediate state after use
- Avoid mutable default values

### 13.2 Node Design

- Single responsibility per node
- Pure functions when possible
- Error handling in each node
- Logging for observability

### 13.3 Workflow Design

- Start simple, add complexity as needed
- Use conditional edges for routing
- Parallelize independent operations
- Include error handling paths

## 14. Conclusion

LangGraph provides a powerful, production-ready framework for orchestrating complex GraphRAG workflows. Key benefits include:

- **Stateful Execution**: Persistent context across workflow steps
- **Flexible Routing**: Conditional logic based on query characteristics
- **Parallel Execution**: Efficient retrieval from multiple sources
- **Streaming Support**: Real-time response generation
- **Checkpointing**: Resume capability and conversation memory
- **Observability**: Built-in logging and visualization

This implementation approach ensures maintainable, testable, and scalable GraphRAG capabilities.

---

**Document Version**: 1.0
**Last Updated**: 2025-12-07
