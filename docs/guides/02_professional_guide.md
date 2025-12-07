# GraphRAG Professional Guide - Technical Implementation & Development Process

## Overview

This guide provides a comprehensive technical walkthrough of the GraphRAG application, covering the complete development process, implementation details, architectural decisions, and best practices. It is intended for software engineers, data scientists, and technical professionals who want to understand, deploy, or extend the system.

---

## Table of Contents

1. [System Architecture](#1-system-architecture)
2. [Technology Stack Deep Dive](#2-technology-stack-deep-dive)
3. [Implementation Roadmap](#3-implementation-roadmap)
4. [Core Components](#4-core-components)
5. [Development Environment Setup](#5-development-environment-setup)
6. [Building the Knowledge Graph](#6-building-the-knowledge-graph)
7. [Implementing the Workflow](#7-implementing-the-workflow)
8. [Testing Strategy](#8-testing-strategy)
9. [Deployment Guide](#9-deployment-guide)
10. [Performance Optimization](#10-performance-optimization)
11. [Monitoring & Observability](#11-monitoring--observability)
12. [Troubleshooting](#12-troubleshooting)

---

## 1. System Architecture

### 1.1 High-Level Architecture

The GraphRAG system implements a **dual-graph architecture** pattern:

```
┌─────────────────────────────────────────────────────────────┐
│                    Presentation Layer                        │
│                   (Streamlit Web UI)                         │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                    Application Layer                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  GraphRAG    │  │    Chat      │  │   Document   │      │
│  │   Service    │  │   Service    │  │   Service    │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                     Domain Layer                             │
│  ┌──────────────────────────────────────────────────┐       │
│  │  Entities: Document, Entity, Chunk, Relationship │       │
│  │  Value Objects: GraphTriplet, VectorEmbedding    │       │
│  │  Repository Interfaces (Anti-Corruption Layer)   │       │
│  └──────────────────────────────────────────────────┘       │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                 Infrastructure Layer                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   Neo4j     │  │  LangGraph  │  │   OpenAI    │         │
│  │ Repository  │  │  Workflow   │  │   Service   │         │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 Architectural Patterns

**Domain-Driven Design (DDD)**:
- Clear bounded contexts
- Entity and value object separation
- Repository pattern with anti-corruption layers
- Aggregate roots for consistency boundaries

**Dependency Injection**:
- Services depend on abstractions (interfaces)
- Concrete implementations injected at runtime
- Enables testing with mocks
- Facilitates technology swaps

**CQRS (Implicit)**:
- Read operations optimized differently than writes
- Neo4j read/write transactions separated
- Query workflows distinct from ingestion pipelines

### 1.3 Design Principles

1. **Separation of Concerns**: Each layer has a single, well-defined responsibility
2. **Dependency Inversion**: High-level modules don't depend on low-level modules
3. **Open/Closed Principle**: Open for extension, closed for modification
4. **Single Responsibility**: Each class/module has one reason to change
5. **Interface Segregation**: Clients don't depend on unused methods

---

## 2. Technology Stack Deep Dive

### 2.1 Core Technologies

| Technology | Version | Purpose | Why Chosen |
|------------|---------|---------|------------|
| Python | 3.11+ | Language | Type hints, async/await, ecosystem |
| Neo4j | 5.x | Graph DB | Native vector search, mature, performant |
| LangGraph | 0.2+ | Workflows | Stateful agents, checkpointing, streaming |
| LangChain | 0.3+ | LLM Framework | Abstractions, integrations, community |
| OpenAI | API v1 | LLM Provider | GPT-4 quality, embedding models |
| Streamlit | 1.41+ | UI | Rapid development, Python-native |
| Pydantic | 2.x | Validation | Type safety, data validation |

### 2.2 Technology Decisions

**Q: Why Neo4j over ArangoDB or other graph databases?**

A: Neo4j provides:
- Native vector indexes (since v5.11)
- Best-in-class Python driver
- Excellent LangChain integration
- Mature ecosystem and tooling
- Strong community support

**Q: Why LangGraph instead of custom orchestration?**

A: LangGraph offers:
- Built-in state management
- Checkpointing for conversation memory
- Streaming support
- Observable workflows
- Production-ready patterns

**Q: Why dual-graph architecture?**

A: Separating concerns:
- **Knowledge Graph (Neo4j)**: Domain knowledge persistence
- **State Graph (LangGraph)**: Workflow orchestration
- Clean separation enables independent optimization

### 2.3 Dependency Overview

**Core Dependencies** (~40 packages):

```
# Primary
langchain==0.3.14
langchain-openai==0.2.14
langgraph==0.2.45
neo4j==5.27.0
openai==1.59.7
streamlit==1.41.1

# Document Processing
PyPDF2==3.0.1
python-docx==1.1.2

# Data & Validation
pydantic==2.10.5
numpy==1.26.4
pandas==2.2.3

# Testing & Quality
pytest==8.3.4
black==24.10.0
mypy==1.14.1

# Monitoring
ragas==0.2.15  # RAG evaluation
```

---

## 3. Implementation Roadmap

### 3.1 Development Phases

**Phase 1: Infrastructure Setup** (Week 1)
- ✅ Set up development environment
- ✅ Configure Neo4j local instance
- ✅ Establish OpenAI API connection
- ⏳ Create graph schema and indexes
- ⏳ Implement basic connection tests

**Phase 2: Domain Layer** (Week 1-2)
- ⏳ Define entities (Document, Entity, Chunk)
- ⏳ Define value objects (GraphTriplet, VectorEmbedding)
- ⏳ Create repository interfaces
- ⏳ Implement domain logic

**Phase 3: Infrastructure Layer** (Week 2-3)
- ⏳ Implement Neo4jGraphRepository
- ⏳ Implement OpenAIService
- ⏳ Create entity extraction service
- ⏳ Implement embedding service
- ⏳ Build document loader

**Phase 4: Application Services** (Week 3-4)
- ⏳ Implement DocumentService
- ⏳ Build GraphRAGService
- ⏳ Create ChatService
- ⏳ Implement LangGraph workflow

**Phase 5: Presentation Layer** (Week 4)
- ⏳ Enhance Streamlit UI
- ⏳ Implement document upload panel
- ⏳ Build chat interface
- ⏳ Add source attribution display

**Phase 6: Testing & Quality** (Week 5)
- ⏳ Unit tests (all components)
- ⏳ Integration tests
- ⏳ Performance benchmarks
- ⏳ Quality metrics (RAGAS)

**Phase 7: Documentation & Polish** (Week 6)
- ✅ Architecture documentation
- ✅ User guides
- ⏳ Code walkthrough
- ⏳ API documentation

### 3.2 Critical Path

The following items are on the critical path:

1. Neo4j schema creation → Entity extraction → Graph construction
2. LangGraph workflow → Retrieval implementation → Response generation
3. UI enhancement → User testing → Production deployment

---

## 4. Core Components

### 4.1 Domain Entities

**Document Entity**:

```python
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any

class SourceType(Enum):
    PDF = "pdf"
    TEXT_FILE = "text_file"
    CLIPBOARD = "clipboard"
    WEB = "web"

@dataclass
class Document:
    """
    Aggregate root for document domain
    """
    id: str
    filename: Optional[str]
    content: str
    source_type: SourceType
    chunk_count: int
    created_at: datetime
    metadata: Dict[str, Any]

    def get_display_name(self) -> str:
        """Get human-readable name"""
        if self.filename:
            return self.filename
        return f"Pasted text ({self.id[:8]}...)"

    def validate(self) -> bool:
        """Business rule validation"""
        if len(self.content) == 0:
            raise ValueError("Document content cannot be empty")
        if self.chunk_count < 1:
            raise ValueError("Document must have at least one chunk")
        return True
```

**Entity Entity** (Graph Node):

```python
@dataclass
class Entity:
    """
    Represents a domain entity extracted from documents
    """
    id: str
    name: str
    entity_type: EntityType
    description: str
    embedding: Optional[List[float]]
    source_document_ids: List[str]
    confidence_score: float
    metadata: Dict[str, Any]

    def merge_with(self, other: 'Entity') -> 'Entity':
        """
        Merge two entities with the same name
        """
        return Entity(
            id=self.id,
            name=self.name,
            entity_type=self.entity_type,
            description=self.description or other.description,
            embedding=self.embedding or other.embedding,
            source_document_ids=list(set(
                self.source_document_ids + other.source_document_ids
            )),
            confidence_score=max(self.confidence_score, other.confidence_score),
            metadata={**self.metadata, **other.metadata}
        )
```

**GraphTriplet Value Object**:

```python
@dataclass(frozen=True)
class GraphTriplet:
    """
    Immutable value object representing entity-relation-entity triplet
    """
    entity1: str
    relationship_type: str
    entity2: str
    context: str
    confidence: float

    def validate(self) -> bool:
        """Ensure triplet is valid"""
        if not self.entity1 or not self.entity2:
            return False
        if not self.relationship_type:
            return False
        if not (0.0 <= self.confidence <= 1.0):
            return False
        return True

    def to_cypher_clause(self) -> str:
        """Convert to Cypher MERGE clause"""
        return f"""
        MERGE (e1:Entity {{name: $entity1}})
        MERGE (e2:Entity {{name: $entity2}})
        MERGE (e1)-[r:{self.relationship_type}]->(e2)
        ON CREATE SET r.context = $context, r.confidence = $confidence
        """
```

### 4.2 Repository Interfaces (ACL)

```python
from abc import ABC, abstractmethod
from typing import List, Tuple, Optional

class IGraphRepository(ABC):
    """
    Anti-Corruption Layer for graph database operations
    """

    @abstractmethod
    def save_document(self, document: Document) -> None:
        """Save document with chunks to graph"""
        pass

    @abstractmethod
    def save_entity(self, entity: Entity) -> None:
        """Save or merge entity"""
        pass

    @abstractmethod
    def save_relationship(self, triplet: GraphTriplet) -> None:
        """Create relationship between entities"""
        pass

    @abstractmethod
    def search_similar_chunks(
        self,
        embedding: List[float],
        top_k: int = 5,
        threshold: float = 0.6
    ) -> List[Tuple[Chunk, float]]:
        """Vector search on chunks"""
        pass

    @abstractmethod
    def traverse_graph(
        self,
        entity_names: List[str],
        max_depth: int = 2,
        limit: int = 10
    ) -> List[GraphPath]:
        """Traverse graph from starting entities"""
        pass
```

### 4.3 Infrastructure Implementation

**Neo4j Repository** (excerpt):

```python
from neo4j import GraphDatabase, Driver
from typing import List, Tuple

class Neo4jGraphRepository(IGraphRepository):
    """
    Concrete implementation of graph repository using Neo4j
    """

    def __init__(
        self,
        uri: str,
        username: str,
        password: str
    ):
        self.driver: Driver = GraphDatabase.driver(
            uri,
            auth=(username, password)
        )
        self._verify_connectivity()
        self._ensure_indexes()

    def _verify_connectivity(self):
        """Ensure Neo4j is accessible"""
        self.driver.verify_connectivity()

    def _ensure_indexes(self):
        """Create required indexes if they don't exist"""
        with self.driver.session() as session:
            # Vector index for chunks
            session.run("""
                CREATE VECTOR INDEX chunk_embeddings IF NOT EXISTS
                FOR (c:Chunk)
                ON c.embedding
                OPTIONS {
                    indexConfig: {
                        `vector.dimensions`: 1536,
                        `vector.similarity_function`: 'cosine'
                    }
                }
            """)

            # Property index for entity names
            session.run("""
                CREATE INDEX entity_name_index IF NOT EXISTS
                FOR (e:Entity)
                ON (e.name)
            """)

    def save_document(self, document: Document) -> None:
        """
        Atomically save document with all chunks
        """
        with self.driver.session() as session:
            session.execute_write(
                self._save_document_tx,
                document
            )

    def _save_document_tx(self, tx, document: Document):
        """Transaction function for document save"""
        # Create document node
        tx.run("""
            CREATE (d:Document {
                id: $id,
                filename: $filename,
                content: $content,
                source_type: $source_type,
                chunk_count: $chunk_count,
                created_at: datetime()
            })
        """,
            id=document.id,
            filename=document.filename,
            content=document.content,
            source_type=document.source_type.value,
            chunk_count=document.chunk_count
        )

    def search_similar_chunks(
        self,
        embedding: List[float],
        top_k: int = 5,
        threshold: float = 0.6
    ) -> List[Tuple[Chunk, float]]:
        """
        Vector similarity search on chunks
        """
        with self.driver.session() as session:
            result = session.run("""
                CALL db.index.vector.queryNodes(
                    'chunk_embeddings',
                    $top_k,
                    $embedding
                ) YIELD node AS chunk, score
                WHERE score >= $threshold
                RETURN chunk, score
                ORDER BY score DESC
            """,
                top_k=top_k,
                embedding=embedding,
                threshold=threshold
            )

            return [
                (self._chunk_from_node(record["chunk"]), record["score"])
                for record in result
            ]
```

### 4.4 LangGraph Workflow

**State Definition**:

```python
from typing import TypedDict, Annotated, Sequence
from langgraph.graph import add_messages

class GraphRAGState(TypedDict):
    """
    State that flows through LangGraph workflow
    """
    # Input
    question: str
    chat_history: Annotated[Sequence[dict], add_messages]

    # Routing
    query_complexity: str
    route: str

    # Extraction
    extracted_entities: list[str]

    # Retrieval
    vector_results: list[dict]
    graph_results: list[dict]

    # Context
    merged_context: str
    source_ids: list[str]

    # Output
    response: str
    error: str | None
```

**Workflow Graph**:

```python
from langgraph.graph import StateGraph, END

def create_graphrag_workflow() -> StateGraph:
    """
    Create the GraphRAG state graph
    """
    workflow = StateGraph(GraphRAGState)

    # Add all nodes
    workflow.add_node("router", router_node)
    workflow.add_node("decomposer", decomposer_node)
    workflow.add_node("entity_extractor", entity_extractor_node)
    workflow.add_node("graph_retriever", graph_retriever_node)
    workflow.add_node("vector_retriever", vector_retriever_node)
    workflow.add_node("context_organizer", context_organizer_node)
    workflow.add_node("generator", generator_node)

    # Set entry point
    workflow.set_entry_point("router")

    # Define flow
    workflow.add_conditional_edges(
        "router",
        route_decision,
        {
            "decompose": "decomposer",
            "extract": "entity_extractor",
            "simple": "vector_retriever"
        }
    )

    workflow.add_edge("decomposer", "entity_extractor")
    workflow.add_edge("entity_extractor", "graph_retriever")
    workflow.add_edge("entity_extractor", "vector_retriever")
    workflow.add_edge("graph_retriever", "context_organizer")
    workflow.add_edge("vector_retriever", "context_organizer")
    workflow.add_edge("context_organizer", "generator")
    workflow.add_edge("generator", END)

    # Compile
    return workflow.compile()
```

---

## 5. Development Environment Setup

### 5.1 Prerequisites

```bash
# Check Python version (3.11+)
python --version

# Check pip
pip --version

# Check git
git --version
```

### 5.2 Project Setup

```bash
# Clone repository
git clone <repo-url>
cd 103-Claud-AskToCreateGraphRAG

# Create virtual environment
python -m venv venv

# Activate (macOS/Linux)
source venv/bin/activate

# Activate (Windows)
venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install -r requirements-dev.txt
```

### 5.3 Neo4j Setup

**Option A: Docker** (Recommended for development):

```bash
docker run \
  --name neo4j-graphrag \
  --publish=7474:7474 \
  --publish=7687:7687 \
  --env NEO4J_AUTH=neo4j/graphrag_password \
  --env NEO4J_PLUGINS='["apoc"]' \
  --volume=$(pwd)/data/neo4j:/data \
  neo4j:5.15

# Verify running
docker ps | grep neo4j-graphrag

# Access browser: http://localhost:7474
```

**Option B: Neo4j Desktop**:

1. Download from [neo4j.com/download](https://neo4j.com/download)
2. Create new project: "GraphRAG"
3. Create new database: "graphrag-dev"
4. Set password: "graphrag_password"
5. Start database
6. Note connection URL: `bolt://localhost:7687`

### 5.4 Environment Configuration

Create `.env` from `.env.example`:

```bash
cp .env.example .env
```

Edit `.env`:

```env
# OpenAI
OPENAI_API_KEY=sk-...your_key_here...

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=graphrag_password

# Application
APP_ENV=development
LOG_LEVEL=DEBUG
```

### 5.5 Initialize Database Schema

```bash
# Run schema initialization script
python scripts/init_neo4j_schema.py
```

This creates:
- Vector indexes
- Property indexes
- Full-text indexes
- Constraints

### 5.6 Verify Setup

```bash
# Run tests
pytest tests/ -v

# Check Neo4j connection
python scripts/test_neo4j_connection.py

# Check OpenAI connection
python scripts/test_openai_connection.py
```

---

## 6. Building the Knowledge Graph

### 6.1 Document Ingestion Pipeline

**Flow**:
```
Upload → Validate → Extract Text → Chunk → Embed → Extract Entities → Build Graph
```

**Implementation**:

```python
class DocumentService:
    """
    Orchestrates document ingestion
    """

    def __init__(
        self,
        graph_repo: IGraphRepository,
        embedding_service: IEmbeddingService,
        entity_extractor: IEntityExtractor
    ):
        self.graph_repo = graph_repo
        self.embedding_service = embedding_service
        self.entity_extractor = entity_extractor

    async def process_document(
        self,
        file_bytes: bytes,
        filename: str,
        source_type: SourceType
    ) -> Document:
        """
        Process document end-to-end
        """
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

        # 5. Flatten and deduplicate entities
        all_triplets = [t for triplets in entity_triplets for t in triplets]
        unique_entities = self._deduplicate_entities(all_triplets)

        # 6. Save to graph (transaction)
        document = Document(
            id=str(uuid.uuid4()),
            filename=filename,
            content=text,
            source_type=source_type,
            chunk_count=len(chunks),
            created_at=datetime.now(),
            metadata={}
        )

        await self._save_to_graph(
            document,
            chunks,
            chunk_embeddings,
            unique_entities,
            all_triplets
        )

        return document
```

### 6.2 Entity Extraction

**Prompt Engineering**:

```python
ENTITY_EXTRACTION_PROMPT = """
You are an expert knowledge graph builder. Extract entities and relationships from the text.

Text:
{text}

Instructions:
1. Extract all significant entities (people, organizations, concepts, technologies, etc.)
2. For each entity, provide:
   - name: The entity name (normalized, e.g., "Python" not "python")
   - type: One of [PERSON, ORGANIZATION, CONCEPT, TECHNOLOGY, LOCATION, EVENT, OTHER]
   - description: Brief description (1 sentence)

3. Extract relationships between entities:
   - entity1: First entity name
   - relationship_type: Type of relationship (USES, DEPENDS_ON, PART_OF, CAUSES, etc.)
   - entity2: Second entity name
   - context: Context where relationship was found

Return ONLY valid JSON in this exact format:
{{
  "entities": [
    {{"name": "Python", "type": "TECHNOLOGY", "description": "A programming language"}},
    ...
  ],
  "relationships": [
    {{"entity1": "Python", "relationship_type": "USED_FOR", "entity2": "Machine Learning", "context": "..."}},
    ...
  ]
}}
"""

class OpenAIEntityExtractor(IEntityExtractor):
    """
    LLM-powered entity extraction
    """

    def __init__(self, openai_client: OpenAI):
        self.client = openai_client

    async def extract_from_text(self, text: str) -> List[GraphTriplet]:
        """
        Extract entities and relationships using GPT-4
        """
        response = await self.client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are an expert knowledge graph builder."},
                {"role": "user", "content": ENTITY_EXTRACTION_PROMPT.format(text=text)}
            ],
            temperature=0.0,  # Deterministic for consistency
            response_format={"type": "json_object"}
        )

        try:
            result = json.loads(response.choices[0].message.content)
            return self._parse_extraction_result(result)
        except json.JSONDecodeError:
            logger.error("Failed to parse entity extraction response")
            return []
```

### 6.3 Graph Construction

**Cypher Patterns**:

```python
def _build_graph_transaction(self, tx, document, chunks, entities, triplets):
    """
    Build complete graph in single transaction
    """

    # Create document node
    tx.run("""
        CREATE (d:Document {
            id: $id,
            filename: $filename,
            created_at: datetime()
        })
    """, id=document.id, filename=document.filename)

    # Create chunk nodes with embeddings
    for chunk, embedding in zip(chunks, chunk_embeddings):
        tx.run("""
            CREATE (c:Chunk {
                id: $id,
                content: $content,
                embedding: $embedding,
                chunk_index: $index
            })
            WITH c
            MATCH (d:Document {id: $doc_id})
            MERGE (c)-[:PART_OF]->(d)
        """,
            id=chunk.id,
            content=chunk.content,
            embedding=embedding.vector,
            index=chunk.chunk_index,
            doc_id=document.id
        )

    # Create/merge entities and relationships
    for triplet in triplets:
        tx.run("""
            MERGE (e1:Entity {name: $entity1})
            ON CREATE SET
                e1.id = randomUUID(),
                e1.type = $type1,
                e1.description = $desc1

            MERGE (e2:Entity {name: $entity2})
            ON CREATE SET
                e2.id = randomUUID(),
                e2.type = $type2,
                e2.description = $desc2

            MERGE (e1)-[r:RELATES {type: $rel_type}]->(e2)
            ON CREATE SET
                r.context = $context,
                r.confidence = $confidence
        """,
            entity1=triplet.entity1,
            entity2=triplet.entity2,
            rel_type=triplet.relationship_type,
            context=triplet.context,
            confidence=triplet.confidence,
            # ... other params
        )
```

---

## 7. Implementing the Workflow

### 7.1 Hybrid Retrieval Implementation

**Vector Retrieval**:

```python
async def vector_retriever_node(state: GraphRAGState) -> GraphRAGState:
    """
    Retrieve using vector similarity
    """
    question = state["question"]

    # Generate query embedding
    embedding = await embedding_service.generate_embedding(question)

    # Search Neo4j vector index
    results = await graph_repo.search_similar_chunks(
        embedding=embedding.vector,
        top_k=5,
        threshold=0.6
    )

    # Format results
    vector_context = [
        {
            "content": chunk.content,
            "source_id": chunk.id,
            "relevance": score,
            "method": "vector"
        }
        for chunk, score in results
    ]

    return {"vector_results": vector_context}
```

**Graph Retrieval**:

```python
async def graph_retriever_node(state: GraphRAGState) -> GraphRAGState:
    """
    Retrieve using graph traversal
    """
    entities = state.get("extracted_entities", [])

    if not entities:
        return {"graph_results": []}

    # Traverse graph from entities
    paths = await graph_repo.traverse_graph(
        entity_names=entities,
        max_depth=2,
        limit=10
    )

    # Convert paths to context
    graph_context = []
    for path in paths:
        context_text = format_graph_path(path)
        graph_context.append({
            "content": context_text,
            "source_id": path.id,
            "relevance": path.relevance_score,
            "method": "graph"
        })

    return {"graph_results": graph_context}
```

**Context Organization (RRF)**:

```python
def context_organizer_node(state: GraphRAGState) -> GraphRAGState:
    """
    Merge results using Reciprocal Rank Fusion
    """
    vector_results = state.get("vector_results", [])
    graph_results = state.get("graph_results", [])

    # Apply RRF scoring
    all_results = []

    for i, result in enumerate(vector_results):
        rrf_score = 1 / (60 + i + 1)  # RRF formula
        all_results.append({**result, "rrf_score": rrf_score})

    for i, result in enumerate(graph_results):
        rrf_score = 1 / (60 + i + 1)
        all_results.append({**result, "rrf_score": rrf_score})

    # Deduplicate and combine scores
    merged = _merge_duplicates(all_results)

    # Sort by combined score
    sorted_results = sorted(
        merged,
        key=lambda x: x["rrf_score"] + x["relevance"],
        reverse=True
    )

    # Build context string
    context = _build_context_string(sorted_results[:10])
    source_ids = [r["source_id"] for r in sorted_results[:10]]

    return {
        "merged_context": context,
        "source_ids": source_ids
    }
```

### 7.2 Streaming Response Generation

```python
async def generator_node_stream(state: GraphRAGState):
    """
    Generate streaming response
    """
    question = state["question"]
    context = state["merged_context"]
    chat_history = state.get("chat_history", [])

    # Build messages
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *chat_history[-5:],  # Last 5 messages
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}
    ]

    # Stream from OpenAI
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

    # Final state
    yield {"response": "".join(response_chunks)}
```

---

## 8. Testing Strategy

### 8.1 Unit Tests

**Test Repository Interface**:

```python
import pytest
from unittest.mock import Mock

def test_graph_repository_save_document():
    """Test document save operation"""
    # Arrange
    mock_driver = Mock()
    repo = Neo4jGraphRepository(driver=mock_driver)
    document = Document(
        id="test-123",
        filename="test.pdf",
        content="Test content",
        source_type=SourceType.PDF,
        chunk_count=1,
        created_at=datetime.now(),
        metadata={}
    )

    # Act
    repo.save_document(document)

    # Assert
    mock_driver.session.assert_called_once()
```

**Test Entity Extraction**:

```python
@pytest.mark.asyncio
async def test_entity_extraction():
    """Test entity extraction from text"""
    # Arrange
    extractor = OpenAIEntityExtractor(openai_client)
    text = "Python is used for machine learning."

    # Act
    triplets = await extractor.extract_from_text(text)

    # Assert
    assert len(triplets) > 0
    assert any(t.entity1 == "Python" for t in triplets)
```

### 8.2 Integration Tests

```python
@pytest.mark.integration
async def test_end_to_end_document_processing(neo4j_test_db):
    """Test complete document ingestion pipeline"""
    # Arrange
    repo = Neo4jGraphRepository(driver=neo4j_test_db)
    service = DocumentService(repo, embedding_service, entity_extractor)

    # Act
    document = await service.process_document(
        file_bytes=test_pdf_bytes,
        filename="test.pdf",
        source_type=SourceType.PDF
    )

    # Assert
    assert document.id is not None
    assert document.chunk_count > 0

    # Verify in database
    with neo4j_test_db.session() as session:
        result = session.run("MATCH (d:Document {id: $id}) RETURN d", id=document.id)
        assert result.single() is not None
```

### 8.3 Performance Tests

```python
@pytest.mark.performance
def test_query_latency():
    """Ensure query latency is acceptable"""
    import time

    start = time.time()
    result = graphrag_service.query("What is Python?")
    elapsed = time.time() - start

    assert elapsed < 5.0  # Max 5 seconds
```

### 8.4 Quality Metrics (RAGAS)

```python
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy

def test_rag_quality():
    """Evaluate RAG quality with RAGAS"""
    # Prepare test set
    questions = ["What is GraphRAG?", "How does it work?"]
    ground_truths = ["...", "..."]

    # Generate answers
    answers = [graphrag_service.query(q) for q in questions]

    # Evaluate
    results = evaluate(
        questions=questions,
        answers=answers,
        ground_truths=ground_truths,
        metrics=[faithfulness, answer_relevancy]
    )

    assert results["faithfulness"] > 0.8
    assert results["answer_relevancy"] > 0.7
```

---

## 9. Deployment Guide

### 9.1 Local Deployment

```bash
# 1. Activate environment
source venv/bin/activate

# 2. Start Neo4j
docker start neo4j-graphrag

# 3. Run Streamlit app
streamlit run src/presentation/ui/app.py

# Access: http://localhost:8501
```

### 9.2 Production Deployment

**Architecture**:

```
[Load Balancer]
       │
       ▼
[App Server 1] [App Server 2] [App Server N]
       │              │              │
       └──────────────┴──────────────┘
                      │
                      ▼
               [Neo4j Aura]
                      │
                      ▼
               [OpenAI API]
```

**Docker Compose** (production):

```yaml
version: '3.8'

services:
  graphrag-app:
    build: .
    ports:
      - "8501:8501"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - NEO4J_URI=${NEO4J_URI}
      - NEO4J_USERNAME=${NEO4J_USERNAME}
      - NEO4J_PASSWORD=${NEO4J_PASSWORD}
    restart: unless-stopped
    depends_on:
      - neo4j

  neo4j:
    image: neo4j:5.15
    ports:
      - "7474:7474"
      - "7687:7687"
    environment:
      - NEO4J_AUTH=neo4j/${NEO4J_PASSWORD}
    volumes:
      - neo4j_data:/data
    restart: unless-stopped

volumes:
  neo4j_data:
```

### 9.3 Cloud Deployment (AWS Example)

```bash
# 1. Use Neo4j Aura (managed)
# Sign up at: https://neo4j.com/cloud/aura/

# 2. Deploy app on AWS ECS/Fargate
aws ecs create-cluster --cluster-name graphrag-cluster

# 3. Create task definition
aws ecs register-task-definition --cli-input-json file://task-definition.json

# 4. Create service
aws ecs create-service \
  --cluster graphrag-cluster \
  --service-name graphrag-service \
  --task-definition graphrag-app \
  --desired-count 2
```

---

## 10. Performance Optimization

### 10.1 Caching Strategy

```python
from functools import lru_cache
from cachetools import TTLCache

# In-memory caching for embeddings
embedding_cache = TTLCache(maxsize=1000, ttl=3600)  # 1 hour

@lru_cache(maxsize=128)
def get_entity_by_name(name: str) -> Optional[Entity]:
    """Cache frequent entity lookups"""
    return graph_repo.get_entity(name)

async def generate_embedding_cached(text: str) -> VectorEmbedding:
    """Cache embeddings to reduce API calls"""
    cache_key = hashlib.md5(text.encode()).hexdigest()

    if cache_key in embedding_cache:
        return embedding_cache[cache_key]

    embedding = await embedding_service.generate_embedding(text)
    embedding_cache[cache_key] = embedding
    return embedding
```

### 10.2 Batch Processing

```python
async def batch_process_chunks(chunks: List[Chunk]):
    """Process chunks in batches for efficiency"""
    BATCH_SIZE = 20

    for i in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[i:i + BATCH_SIZE]

        # Parallel embedding generation
        embeddings = await asyncio.gather(*[
            embedding_service.generate_embedding(chunk.content)
            for chunk in batch
        ])

        # Batch insert to Neo4j
        with driver.session() as session:
            session.run("""
                UNWIND $chunks AS chunk_data
                CREATE (c:Chunk {
                    id: chunk_data.id,
                    content: chunk_data.content,
                    embedding: chunk_data.embedding
                })
            """, chunks=[
                {"id": c.id, "content": c.content, "embedding": e.vector}
                for c, e in zip(batch, embeddings)
            ])
```

### 10.3 Query Optimization

```python
# Good: Use parameters and indexes
session.run("""
    MATCH (e:Entity {name: $name})
    RETURN e
""", name="Python")

# Bad: String interpolation
session.run(f"MATCH (e:Entity {{name: '{name}'}}) RETURN e")

# Good: Limit early
session.run("""
    MATCH (e:Entity)-[r]->(related:Entity)
    WITH e, related LIMIT 100
    RETURN e, collect(related)
""")

# Bad: Limit late
session.run("""
    MATCH (e:Entity)-[r]->(related:Entity)
    RETURN e, collect(related)
    LIMIT 100
""")
```

---

## 11. Monitoring & Observability

### 11.1 Logging

```python
import logging
from loguru import logger

# Configure structured logging
logger.add(
    "logs/graphrag_{time}.log",
    rotation="1 day",
    retention="30 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}"
)

# Usage
logger.info("Processing document", document_id=doc.id, chunk_count=len(chunks))
logger.error("Entity extraction failed", error=str(e), chunk_id=chunk.id)
```

### 11.2 Metrics Collection

```python
from prometheus_client import Counter, Histogram, Gauge

# Define metrics
query_counter = Counter('graphrag_queries_total', 'Total queries processed')
query_latency = Histogram('graphrag_query_latency_seconds', 'Query latency')
active_users = Gauge('graphrag_active_users', 'Active users')

# Usage
@query_latency.time()
async def process_query(question: str):
    query_counter.inc()
    # ... process query
```

### 11.3 Health Checks

```python
from fastapi import FastAPI, status

app = FastAPI()

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    checks = {
        "neo4j": await check_neo4j_health(),
        "openai": await check_openai_health(),
    }

    if all(checks.values()):
        return {"status": "healthy", "checks": checks}
    else:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy", "checks": checks}
        )
```

---

## 12. Troubleshooting

### 12.1 Common Issues

**Issue: Neo4j Connection Timeout**

```python
# Diagnosis
logger.error("Neo4j connection failed")

# Solution
# 1. Check Neo4j is running
docker ps | grep neo4j

# 2. Verify connection string
echo $NEO4J_URI

# 3. Test connection
from neo4j import GraphDatabase
driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password"))
driver.verify_connectivity()
```

**Issue: OpenAI Rate Limit**

```python
# Solution: Implement exponential backoff
import backoff

@backoff.on_exception(
    backoff.expo,
    openai.RateLimitError,
    max_tries=5
)
async def generate_with_retry(prompt: str):
    return await openai_client.chat.completions.create(...)
```

**Issue: Slow Query Performance**

```bash
# Diagnosis: Check query execution plan
EXPLAIN MATCH (e:Entity {name: 'Python'}) RETURN e

# Solutions:
# 1. Ensure indexes exist
SHOW INDEXES

# 2. Optimize Cypher query
# 3. Reduce graph traversal depth
# 4. Enable query caching
```

---

## Conclusion

This professional guide provides a comprehensive technical walkthrough of the GraphRAG system. For questions, refer to:

- **Architecture Documentation**: In-depth design details
- **API Documentation**: Generated from code
- **Code Walkthrough**: Step-by-step code explanation
- **FAQ**: Common questions and answers

---

**Document Version**: 1.0
**Last Updated**: 2025-12-07
**Audience**: Software engineers, data scientists, technical professionals
**Reading Time**: ~60 minutes
