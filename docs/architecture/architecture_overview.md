# GraphRAG Architecture Overview

## Executive Summary

This document outlines the comprehensive architecture for a production-ready GraphRAG (Graph-based Retrieval-Augmented Generation) application that combines the power of knowledge graphs, vector embeddings, and large language models to provide superior question-answering capabilities compared to traditional vector-only RAG systems.

**Key Performance Metrics:**
- Up to 35% improvement in answer precision vs. vector-only RAG
- Answer correctness: 80%+ (GraphRAG) vs. 50% (traditional RAG)
- Multi-hop reasoning capabilities enabled through graph traversal

## 1. System Vision

### Purpose
Fill the jagged intelligence gap in LLM applications by leveraging structured knowledge representation through graphs, enabling:
- **Context-Aware Retrieval**: Understanding relationships between entities
- **Multi-Hop Reasoning**: Traversing connections to find relevant context
- **Domain-Specific Intelligence**: Building rich knowledge graphs from domain documents

### Core Innovation: Dual-Graph Architecture

Our system employs a **dual-graph architecture** that separates concerns:

1. **Knowledge Graph (Neo4j)**
   - Stores entities and relationships extracted from documents
   - Enables semantic search via vector embeddings
   - Supports graph traversal for multi-hop reasoning
   - Persistent domain knowledge representation

2. **State Graph (LangGraph)**
   - Orchestrates the AI agent workflow
   - Manages conversation state and context
   - Implements routing and decision logic
   - Handles query decomposition and planning

## 2. Architectural Principles

### 2.1 Domain-Driven Design (DDD)

The system follows DDD principles with clear bounded contexts:

```
┌─────────────────────────────────────────────────────────┐
│                     PRESENTATION                         │
│              (Streamlit UI - Two Panels)                 │
└────────────────┬────────────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────────────┐
│                     APPLICATION                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ GraphRAG     │  │ Chat         │  │ Document     │  │
│  │ Service      │  │ Service      │  │ Service      │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└────────────────┬────────────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────────────┐
│                      DOMAIN                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ Entities     │  │ Value        │  │ Repository   │  │
│  │ (Document,   │  │ Objects      │  │ Interfaces   │  │
│  │  Entity,     │  │ (Graph       │  │ (ACL)        │  │
│  │  Relation)   │  │  Triplet)    │  │              │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└────────────────┬────────────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────────────┐
│                  INFRASTRUCTURE                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ Neo4j        │  │ OpenAI       │  │ LangGraph    │  │
│  │ Repository   │  │ Service      │  │ Workflow     │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### 2.2 Anti-Corruption Layers (ACL)

Repository interfaces act as ACLs, protecting domain logic from external dependencies:
- `IGraphRepository`: Abstracts Neo4j operations
- `ILLMService`: Abstracts OpenAI/LLM provider
- `IDocumentRepository`: Abstracts document storage

This enables:
- Testing with mock implementations
- Swapping infrastructure components without domain changes
- Clear separation of concerns

## 3. Core Components

### 3.1 Knowledge Graph Layer (Neo4j)

**Purpose**: Persistent storage of domain knowledge as an interconnected graph.

**Key Features**:
- **Entity Storage**: Nodes representing domain entities (People, Concepts, Events, etc.)
- **Relationship Mapping**: Edges with typed relationships (RELATES_TO, MENTIONS, CAUSES, etc.)
- **Hybrid Indexing**:
  - Vector indexes for semantic similarity search
  - Keyword indexes for exact match retrieval
  - Full-text search capabilities

**Graph Schema**:
```cypher
// Entity Node
(:Entity {
  id: string,
  name: string,
  type: string,
  description: string,
  embedding: vector[1536],
  source_document_ids: [string]
})

// Document Node
(:Document {
  id: string,
  filename: string,
  content: string,
  embedding: vector[1536],
  chunk_count: int,
  created_at: datetime
})

// Chunk Node
(:Chunk {
  id: string,
  content: string,
  embedding: vector[1536],
  chunk_index: int,
  parent_document_id: string
})

// Relationships
(:Entity)-[:RELATES_TO {strength: float, context: string}]->(:Entity)
(:Entity)-[:MENTIONED_IN]->(:Chunk)
(:Chunk)-[:PART_OF]->(:Document)
```

### 3.2 State Graph Layer (LangGraph)

**Purpose**: Orchestrate the GraphRAG workflow with stateful agent behavior.

**Workflow Nodes**:
1. **ROUTER**: Determines query type and routing strategy
2. **DECOMPOSER**: Breaks complex questions into sub-queries
3. **ENTITY_EXTRACTOR**: Identifies entities in user query
4. **GRAPH_RETRIEVER**: Traverses knowledge graph for context
5. **VECTOR_RETRIEVER**: Performs semantic similarity search
6. **CONTEXT_ORGANIZER**: Merges and ranks retrieved context
7. **GENERATOR**: Produces final answer with LLM

**State Flow**:
```
User Query → ROUTER → DECOMPOSER (if complex)
                ↓
        ENTITY_EXTRACTOR
                ↓
     ┌──────────┴──────────┐
     ↓                      ↓
GRAPH_RETRIEVER    VECTOR_RETRIEVER
     └──────────┬──────────┘
                ↓
      CONTEXT_ORGANIZER
                ↓
           GENERATOR
                ↓
          Response
```

### 3.3 Hybrid Retrieval Strategy

**Three-Pronged Approach**:

1. **Vector Retrieval** (Semantic Similarity)
   - Embeds query using OpenAI embeddings
   - Searches vector index for similar chunks/entities
   - Best for: Conceptual similarity, paraphrased content

2. **Keyword Retrieval** (Exact Match)
   - Full-text search on Neo4j indexes
   - Best for: Specific terms, names, technical jargon

3. **Graph Traversal** (Relational Context)
   - Starts from identified entities
   - Traverses relationships (1-3 hops)
   - Best for: Multi-hop questions, "Why", "How" questions

**Merging Strategy**:
- Reciprocal Rank Fusion (RRF) for combining results
- Relevance scoring based on:
  - Vector similarity score
  - Graph path distance
  - Entity frequency
  - Source diversity

## 4. Document Processing Pipeline

### 4.1 Ingestion Workflow

```
Document Upload → Validation → Chunking → Embedding → Entity Extraction → Graph Construction
```

**Detailed Steps**:

1. **Document Validation**
   - File type verification (PDF, TXT, DOCX)
   - Size limits (max 10MB)
   - Content extraction

2. **Chunking Strategy**
   - Recursive Character Text Splitter
   - Chunk size: 1000 characters
   - Overlap: 200 characters
   - Preserves semantic boundaries (paragraphs, sentences)

3. **Embedding Generation**
   - Model: `text-embedding-3-small` (OpenAI)
   - Dimension: 1536
   - Cached to avoid redundant API calls

4. **Entity Extraction** (LLM-Powered)
   - Uses GPT-4 for structured extraction
   - Prompt engineering for consistent output
   - Extracts: entities, types, descriptions, relationships
   - Output format: JSON with entity-relation triplets

5. **Graph Construction**
   - Create/merge entity nodes
   - Create/update relationships
   - Link entities to source chunks
   - Update embeddings and metadata

### 4.2 Entity Extraction Prompt Strategy

```python
ENTITY_EXTRACTION_PROMPT = """
You are an expert knowledge graph builder. Extract entities and relationships from the text.

Text: {chunk_content}

Extract:
1. Entities: Name, Type (Person/Organization/Concept/Event/Location), Description
2. Relationships: Entity1, Relationship_Type, Entity2, Context

Return JSON:
{
  "entities": [
    {"name": "...", "type": "...", "description": "..."}
  ],
  "relationships": [
    {"entity1": "...", "type": "...", "entity2": "...", "context": "..."}
  ]
}
"""
```

## 5. Query Processing Pipeline

### 5.1 Query Understanding

**Steps**:
1. **Intent Classification**: Question type (factual, analytical, comparative)
2. **Entity Recognition**: Extract mentioned entities
3. **Complexity Assessment**: Simple vs. multi-hop question
4. **Query Decomposition**: Break into sub-queries if needed

### 5.2 Context Retrieval

**Parallel Retrieval Execution**:
```python
# Execute in parallel
vector_results = await vector_search(query_embedding)
graph_results = await graph_traverse(extracted_entities)
keyword_results = await keyword_search(query_terms)

# Merge with RRF
merged_context = reciprocal_rank_fusion([
    vector_results,
    graph_results,
    keyword_results
])
```

**Relevance Filtering**:
- Minimum similarity threshold: 0.6
- Maximum context size: 4000 tokens
- Diversity-aware selection (different sources)

### 5.3 Response Generation

**Context Augmentation**:
```python
SYSTEM_PROMPT = """
You are a knowledgeable assistant with access to a knowledge graph.
Use the provided context to answer questions accurately.

Context from Knowledge Graph:
{graph_context}

Conversation History:
{chat_history}

Guidelines:
- Answer based on the context provided
- Cite sources when possible
- If uncertain, acknowledge limitations
- Maintain conversation continuity
"""
```

**Generation Parameters**:
- Model: GPT-4 Turbo
- Temperature: 0.7
- Max tokens: 1000
- Streaming: Enabled for better UX

## 6. Technology Stack

### 6.1 Core Technologies

| Component | Technology | Version | Purpose |
|-----------|-----------|---------|----------|
| Language | Python | 3.11+ | Core implementation |
| Graph Database | Neo4j | 5.x | Knowledge graph storage |
| Vector Operations | Neo4j Vector Index | - | Semantic search |
| LLM Provider | OpenAI | API v1 | GPT-4 for generation |
| Workflow Engine | LangGraph | 0.2+ | Agent orchestration |
| LLM Framework | LangChain | 0.3+ | LLM abstractions |
| UI Framework | Streamlit | 1.41+ | Web interface |
| Document Processing | PyPDF2, python-docx | Latest | File parsing |

### 6.2 Dependencies

**Key Libraries**:
- `neo4j`: Python driver for Neo4j database
- `langchain`: LLM application framework
- `langchain-openai`: OpenAI integrations
- `langgraph`: Stateful agent workflows
- `openai`: Direct OpenAI API access
- `streamlit`: Web UI framework
- `pydantic`: Data validation
- `python-dotenv`: Environment management

## 7. Data Flow Architecture

### 7.1 Document Ingestion Flow

```
┌─────────────┐
│   User UI   │
└──────┬──────┘
       │ Upload PDF/TXT
       ▼
┌─────────────────┐
│ Document Loader │
│  - Validate     │
│  - Extract Text │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Text Splitter   │
│  - Chunk (1000) │
│  - Overlap(200) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ OpenAI Embedder │
│  - Embed chunks │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Entity Extract. │
│  - GPT-4 call   │
│  - Parse JSON   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Neo4j Graph   │
│  - Create nodes │
│  - Create edges │
│  - Store embeds │
└─────────────────┘
```

### 7.2 Query Answering Flow

```
┌─────────────┐
│  User Query │
└──────┬──────┘
       │
       ▼
┌──────────────────┐
│ LangGraph Router │
└────────┬─────────┘
         │
    ┌────┴────┐
    │ Complex?│
    └────┬────┘
         │ Yes
         ▼
┌─────────────────┐
│  Decomposer     │
└────────┬────────┘
         │
         ▼
┌─────────────────────┐
│ Entity Extraction   │
└──────────┬──────────┘
           │
    ┌──────┴──────┐
    ▼             ▼
┌─────────┐  ┌─────────┐
│ Vector  │  │ Graph   │
│ Search  │  │ Traverse│
└────┬────┘  └────┬────┘
     │            │
     └─────┬──────┘
           ▼
┌──────────────────┐
│ Context Merger   │
│  (RRF)           │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ GPT-4 Generator  │
│  + Chat History  │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│   UI Display     │
│  + Sources       │
└──────────────────┘
```

## 8. Best Practices Implementation (2025)

### 8.1 Advanced RAG Patterns

**Pre-Retrieval Optimizations**:
- Query expansion using LLM
- Entity linking to knowledge graph
- Query rewriting for clarity
- Hypothetical document embedding (HyDE)

**Post-Retrieval Enhancements**:
- Re-ranking with cross-encoder
- Context compression
- Source attribution and citation
- Confidence scoring

**Modular RAG Architecture**:
- Separate concerns: retrieval, ranking, generation
- Plugin-based retriever system
- Configurable routing logic
- Observable workflow steps

### 8.2 Knowledge Graph Optimization

**Task-Dependent Tuning**:
- Chunk size optimization per document type
- Keyword density analysis
- Top-K retrieval tuning (5-10 for multi-hop)
- Graph depth limits (1-3 hops)

**Graph Quality**:
- Entity deduplication and merging
- Relationship confidence scoring
- Periodic graph cleaning
- Community detection for clusters

### 8.3 Performance Considerations

**Caching Strategy**:
- Embedding cache (Redis/In-memory)
- Query result cache with TTL
- Graph subgraph materialization
- Frequent query patterns

**Scalability**:
- Async/await for parallel operations
- Batch processing for embeddings
- Connection pooling for Neo4j
- Rate limiting for OpenAI API

**Monitoring**:
- Query latency tracking
- Retrieval quality metrics
- LLM token usage
- Graph query performance

## 9. Security & Privacy

### 9.1 Data Protection
- API key management via environment variables
- User data isolation in multi-tenant scenarios
- Secure graph access controls
- Audit logging for sensitive operations

### 9.2 Input Validation
- File upload size limits (10MB)
- Content sanitization
- Injection attack prevention (Cypher queries)
- Rate limiting on API endpoints

## 10. Testing Strategy

### 10.1 Unit Tests
- Entity extraction accuracy
- Relationship mapping correctness
- Embedding generation validation
- Graph query unit tests

### 10.2 Integration Tests
- End-to-end document ingestion
- Query answering pipeline
- Neo4j connection handling
- OpenAI API integration

### 10.3 Quality Metrics
- Retrieval precision/recall
- Answer relevance scoring (RAGAS)
- Graph connectivity metrics
- Response latency benchmarks

## 11. Deployment Architecture

### 11.1 Development Environment
```
Local Machine
├── Python 3.11+
├── Neo4j Desktop (local instance)
├── .env file (API keys)
└── Streamlit dev server
```

### 11.2 Production Environment (Future)
```
Cloud Platform (AWS/Azure/GCP)
├── Application Server (Docker/K8s)
├── Neo4j Aura (Managed Graph DB)
├── Vector Caching (Redis)
├── Load Balancer
└── Monitoring (Prometheus/Grafana)
```

## 12. Future Enhancements

### Phase 2
- Multi-modal support (images, tables)
- Real-time document sync
- Collaborative knowledge graphs
- Advanced visualizations

### Phase 3
- Federated learning across graphs
- Automated schema evolution
- Graph neural networks for ranking
- Multi-language support

## 13. Conclusion

This architecture represents a state-of-the-art GraphRAG system that combines:
- **Structured Knowledge**: Neo4j knowledge graphs
- **Semantic Understanding**: Vector embeddings
- **Intelligent Orchestration**: LangGraph workflows
- **Clean Architecture**: Domain-Driven Design principles

The dual-graph architecture ensures separation of concerns while maximizing the benefits of both knowledge representation (Neo4j) and workflow management (LangGraph).

## 14. References & Sources

**Research & Best Practices**:
- [GraphRAG Survey (Jan 2025) - arXiv](https://arxiv.org/abs/2501.00309)
- [Microsoft GraphRAG Documentation](https://microsoft.github.io/graphrag/)
- [Neo4j: What is GraphRAG?](https://neo4j.com/blog/genai/what-is-graphrag/)
- [AWS GraphRAG Blog](https://aws.amazon.com/blogs/machine-learning/improving-retrieval-augmented-generation-accuracy-with-graphrag/)

**Implementation Guides**:
- [Neo4j GraphRAG Workflow with LangChain and LangGraph](https://neo4j.com/blog/developer/neo4j-graphrag-workflow-langchain-langgraph/)
- [LangChain: Enhancing RAG with Knowledge Graphs](https://blog.langchain.com/enhancing-rag-based-applications-accuracy-by-constructing-and-leveraging-knowledge-graphs/)
- [OpenAI Cookbook: RAG with Graph DB](https://cookbook.openai.com/examples/rag_with_graph_db)

**Technical Resources**:
- [Neo4j GraphRAG Python Documentation](https://neo4j.com/docs/neo4j-graphrag-python/current/user_guide_rag.html)
- [LangChain Graph QA Tutorial](https://python.langchain.com/docs/tutorials/graph/)
- [Awesome GraphRAG Resources](https://github.com/DEEP-PolyU/Awesome-GraphRAG)

---

**Document Version**: 1.0
**Last Updated**: 2025-12-07
**Author**: GraphRAG Architecture Team
