# Neo4j Integration Strategy for GraphRAG

## 1. Overview

This document outlines the comprehensive strategy for integrating Neo4j as the knowledge graph database for the GraphRAG application. Neo4j was selected for its mature ecosystem, excellent Python support, and native vector search capabilities.

## 2. Why Neo4j?

### 2.1 Advantages

**Native Graph Capabilities**:
- Property graph model (nodes, relationships, properties)
- Cypher query language (declarative, SQL-like)
- ACID transactions for data consistency
- Efficient graph traversal algorithms

**Vector Search Integration**:
- Native vector indexes (introduced in Neo4j 5.11)
- Hybrid search (combine graph + vector + keyword)
- Single database for all retrieval strategies
- No need for separate vector store

**Ecosystem & Tooling**:
- Neo4j Desktop for local development
- Neo4j Aura for cloud hosting
- Neo4j Browser for visualization
- Comprehensive Python driver (`neo4j`)
- Integration with LangChain via `langchain-neo4j`

**Performance**:
- Optimized for relationship traversal
- Index-backed lookups
- Query optimization
- Scalable to billions of nodes/relationships

### 2.2 Comparison with Alternatives

| Feature | Neo4j | ArangoDB | NetworkX + ChromaDB |
|---------|-------|----------|----------------------|
| Graph Performance | Excellent | Good | Limited (in-memory) |
| Vector Search | Native | Native | Separate (ChromaDB) |
| Query Language | Cypher | AQL | Python API |
| Cloud Options | Neo4j Aura | ArangoDB Cloud | Self-hosted |
| LangChain Support | Excellent | Limited | Moderate |
| Visualization | Built-in | Built-in | External tools |

**Decision**: Neo4j provides the best combination of graph performance, vector search, and ecosystem maturity for our GraphRAG use case.

## 3. Architecture Integration

### 3.1 Connection Architecture

```python
# Domain Layer - Repository Interface (Anti-Corruption Layer)
class IGraphRepository(ABC):
    """Abstract interface protecting domain from infrastructure"""
    @abstractmethod
    def save_document(self, document: Document) -> None: pass

    @abstractmethod
    def search_similar(self, query_embedding: List[float], top_k: int) -> List[Tuple[Any, float]]: pass

    @abstractmethod
    def traverse_graph(self, entity_ids: List[str], max_depth: int) -> List[GraphPath]: pass


# Infrastructure Layer - Neo4j Implementation
class Neo4jGraphRepository(IGraphRepository):
    """Concrete implementation using Neo4j driver"""
    def __init__(self, uri: str, username: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(username, password))

    def save_document(self, document: Document) -> None:
        with self.driver.session() as session:
            session.execute_write(self._create_document_transaction, document)
```

### 3.2 Dependency Injection

```python
# Application Service Layer
class GraphRAGService:
    def __init__(self, graph_repo: IGraphRepository):
        self.graph_repo = graph_repo  # Depends on interface, not implementation

# Dependency injection at application startup
graph_repo = Neo4jGraphRepository(
    uri="bolt://localhost:7687",
    username="neo4j",
    password=os.getenv("NEO4J_PASSWORD")
)
graphrag_service = GraphRAGService(graph_repo=graph_repo)
```

**Benefits**:
- Domain layer remains independent of Neo4j
- Easy to swap implementations for testing
- Clear separation of concerns
- Testable with mock repositories

## 4. Graph Schema Design

### 4.1 Node Types

**Document Node**:
```cypher
CREATE (d:Document {
  id: string,           // UUID
  filename: string,     // Original filename
  content: string,      // Full document text
  source_type: string,  // PDF, TEXT, CLIPBOARD
  chunk_count: int,     // Number of chunks
  created_at: datetime, // Timestamp
  metadata: map         // Additional properties
})
```

**Chunk Node**:
```cypher
CREATE (c:Chunk {
  id: string,                // UUID
  content: string,           // Chunk text
  embedding: vector[1536],   // OpenAI embedding
  chunk_index: int,          // Position in document
  parent_document_id: string,// Reference to document
  token_count: int,          // Token count
  created_at: datetime
})
```

**Entity Node**:
```cypher
CREATE (e:Entity {
  id: string,                // UUID
  name: string,              // Entity name (unique key)
  type: string,              // PERSON, CONCEPT, etc.
  description: string,       // Entity description
  embedding: vector[1536],   // Semantic embedding
  source_document_ids: list, // List of source document IDs
  confidence_score: float,   // Extraction confidence (0-1)
  created_at: datetime,
  metadata: map
})
```

### 4.2 Relationship Types

**Document-Chunk Relationships**:
```cypher
// Chunk belongs to document
(c:Chunk)-[:PART_OF]->(d:Document)
```

**Entity-Chunk Relationships**:
```cypher
// Entity was mentioned in chunk
(e:Entity)-[:MENTIONED_IN {
  context: string,    // Surrounding context
  position: int       // Position in chunk
}]->(c:Chunk)
```

**Entity-Entity Relationships**:
```cypher
// Entities are related
(e1:Entity)-[:RELATES_TO {
  type: string,       // Relationship type (CAUSES, DEPENDS_ON, etc.)
  strength: float,    // Relationship strength (0-1)
  context: string,    // Context where relationship was found
  bidirectional: bool // Is relationship symmetric?
}]->(e2:Entity)
```

### 4.3 Index Strategy

**Vector Indexes** (for semantic search):
```cypher
// Create vector index for chunks
CREATE VECTOR INDEX chunk_embeddings IF NOT EXISTS
FOR (c:Chunk)
ON c.embedding
OPTIONS {
  indexConfig: {
    `vector.dimensions`: 1536,
    `vector.similarity_function`: 'cosine'
  }
}

// Create vector index for entities
CREATE VECTOR INDEX entity_embeddings IF NOT EXISTS
FOR (e:Entity)
ON e.embedding
OPTIONS {
  indexConfig: {
    `vector.dimensions`: 1536,
    `vector.similarity_function`: 'cosine'
  }
}
```

**Property Indexes** (for exact lookups):
```cypher
// Index on entity name for fast lookups
CREATE INDEX entity_name_index IF NOT EXISTS
FOR (e:Entity)
ON (e.name)

// Index on document ID
CREATE INDEX document_id_index IF NOT EXISTS
FOR (d:Document)
ON (d.id)

// Composite index for chunk queries
CREATE INDEX chunk_document_index IF NOT EXISTS
FOR (c:Chunk)
ON (c.parent_document_id, c.chunk_index)
```

**Full-Text Indexes** (for keyword search):
```cypher
// Full-text search on chunk content
CREATE FULLTEXT INDEX chunk_content_fulltext IF NOT EXISTS
FOR (c:Chunk)
ON EACH [c.content]

// Full-text search on entity names and descriptions
CREATE FULLTEXT INDEX entity_fulltext IF NOT EXISTS
FOR (e:Entity)
ON EACH [e.name, e.description]
```

## 5. Query Patterns

### 5.1 Vector Similarity Search

**Find similar chunks**:
```cypher
CALL db.index.vector.queryNodes(
  'chunk_embeddings',
  $top_k,
  $query_embedding
) YIELD node AS chunk, score
WHERE score >= $similarity_threshold
RETURN
  chunk.id AS chunk_id,
  chunk.content AS content,
  score
ORDER BY score DESC
```

**Find similar entities**:
```cypher
CALL db.index.vector.queryNodes(
  'entity_embeddings',
  $top_k,
  $query_embedding
) YIELD node AS entity, score
RETURN
  entity.name AS name,
  entity.type AS type,
  entity.description AS description,
  score
ORDER BY score DESC
```

### 5.2 Graph Traversal Queries

**Multi-hop entity relationships**:
```cypher
// Find paths between two entities (up to 3 hops)
MATCH path = (e1:Entity {name: $entity1})-[r*1..3]-(e2:Entity {name: $entity2})
RETURN
  path,
  [rel IN relationships(path) | {
    type: type(rel),
    strength: rel.strength,
    context: rel.context
  }] AS relationships,
  length(path) AS path_length
ORDER BY path_length ASC
LIMIT 10
```

**Entity neighborhood exploration**:
```cypher
// Get all entities related to a specific entity
MATCH (e:Entity {name: $entity_name})-[r]-(related:Entity)
RETURN
  related.name AS related_entity,
  related.type AS entity_type,
  type(r) AS relationship_type,
  r.strength AS strength,
  r.context AS context
ORDER BY r.strength DESC
LIMIT 20
```

**Find chunks mentioning related entities**:
```cypher
// Get chunks that mention entities related to the query entities
MATCH (e:Entity)
WHERE e.name IN $query_entities
MATCH (e)-[:MENTIONED_IN]->(c:Chunk)
RETURN DISTINCT
  c.id AS chunk_id,
  c.content AS content,
  c.embedding AS embedding,
  collect(DISTINCT e.name) AS mentioned_entities
```

### 5.3 Hybrid Retrieval Queries

**Combine vector + graph traversal**:
```python
def hybrid_retrieve(query_embedding: List[float], entities: List[str], top_k: int = 5):
    """
    Combines vector search with graph traversal
    """
    with driver.session() as session:
        result = session.run("""
            // Step 1: Vector search for similar chunks
            CALL db.index.vector.queryNodes('chunk_embeddings', $top_k * 2, $query_embedding)
            YIELD node AS chunk, score AS vector_score

            // Step 2: Find chunks connected to query entities via graph
            WITH collect({chunk: chunk, score: vector_score}) AS vector_results
            UNWIND $entities AS entity_name
            MATCH (e:Entity {name: entity_name})-[:MENTIONED_IN]->(c:Chunk)
            WITH vector_results, collect(DISTINCT c) AS graph_chunks

            // Step 3: Merge results with reciprocal rank fusion
            UNWIND vector_results AS vr
            WITH vr.chunk AS chunk, vr.score AS v_score, graph_chunks
            WITH chunk, v_score,
                 CASE WHEN chunk IN graph_chunks THEN 1.0 ELSE 0.0 END AS g_score
            WITH chunk, (0.5 * v_score + 0.5 * g_score) AS combined_score

            RETURN
                chunk.id AS chunk_id,
                chunk.content AS content,
                combined_score
            ORDER BY combined_score DESC
            LIMIT $top_k
        """, query_embedding=query_embedding, entities=entities, top_k=top_k)

        return [record for record in result]
```

## 6. Transaction Management

### 6.1 Write Transactions

**Atomic document ingestion**:
```python
def save_document_with_entities(self, document: Document, entities: List[GraphTriplet]):
    """
    Atomically save document, chunks, entities, and relationships
    """
    with self.driver.session() as session:
        session.execute_write(
            self._save_document_transaction,
            document,
            entities
        )

def _save_document_transaction(self, tx, document: Document, entities: List[GraphTriplet]):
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
    """, **document.dict())

    # Create chunks
    for chunk in document.chunks:
        tx.run("""
            CREATE (c:Chunk {
                id: $id,
                content: $content,
                embedding: $embedding,
                chunk_index: $chunk_index,
                parent_document_id: $parent_document_id,
                token_count: $token_count,
                created_at: datetime()
            })
            WITH c
            MATCH (d:Document {id: $parent_document_id})
            MERGE (c)-[:PART_OF]->(d)
        """, **chunk.dict())

    # Create/merge entities and relationships
    for triplet in entities:
        tx.run("""
            MERGE (e1:Entity {name: $entity1})
            ON CREATE SET
                e1.id = randomUUID(),
                e1.type = $entity1_type,
                e1.description = $entity1_desc,
                e1.source_document_ids = [$doc_id],
                e1.created_at = datetime()
            ON MATCH SET
                e1.source_document_ids = e1.source_document_ids + $doc_id

            MERGE (e2:Entity {name: $entity2})
            ON CREATE SET
                e2.id = randomUUID(),
                e2.type = $entity2_type,
                e2.description = $entity2_desc,
                e2.source_document_ids = [$doc_id],
                e2.created_at = datetime()
            ON MATCH SET
                e2.source_document_ids = e2.source_document_ids + $doc_id

            MERGE (e1)-[r:RELATES_TO {type: $rel_type}]->(e2)
            ON CREATE SET
                r.strength = $strength,
                r.context = $context
            ON MATCH SET
                r.strength = (r.strength + $strength) / 2.0  // Average strength
        """,
        entity1=triplet.entity1,
        entity2=triplet.entity2,
        rel_type=triplet.relationship_type,
        strength=triplet.confidence,
        context=triplet.context,
        doc_id=document.id,
        # ... other parameters
        )
```

### 6.2 Read Transactions

**Consistent reads**:
```python
def search_similar_chunks(self, query_embedding: List[float], top_k: int = 5):
    """
    Search for similar chunks using read transaction
    """
    with self.driver.session() as session:
        result = session.execute_read(
            self._search_similar_chunks_tx,
            query_embedding,
            top_k
        )
        return result

def _search_similar_chunks_tx(self, tx, query_embedding: List[float], top_k: int):
    result = tx.run("""
        CALL db.index.vector.queryNodes('chunk_embeddings', $top_k, $query_embedding)
        YIELD node AS chunk, score
        RETURN chunk, score
        ORDER BY score DESC
    """, query_embedding=query_embedding, top_k=top_k)

    return [(Chunk.from_neo4j(record["chunk"]), record["score"])
            for record in result]
```

## 7. Connection Management

### 7.1 Connection Pooling

```python
class Neo4jConnectionManager:
    """Manages Neo4j driver lifecycle with connection pooling"""

    def __init__(
        self,
        uri: str,
        username: str,
        password: str,
        max_connection_lifetime: int = 3600,
        max_connection_pool_size: int = 50,
        connection_acquisition_timeout: int = 60,
    ):
        self.driver = GraphDatabase.driver(
            uri,
            auth=(username, password),
            max_connection_lifetime=max_connection_lifetime,
            max_connection_pool_size=max_connection_pool_size,
            connection_acquisition_timeout=connection_acquisition_timeout,
        )

    def close(self):
        """Close driver and release resources"""
        self.driver.close()

    def verify_connectivity(self):
        """Verify connection to database"""
        self.driver.verify_connectivity()
```

### 7.2 Session Management

```python
@contextmanager
def get_session(database: str = "neo4j"):
    """Context manager for Neo4j sessions"""
    session = driver.session(database=database)
    try:
        yield session
    finally:
        session.close()

# Usage
with get_session() as session:
    result = session.run("MATCH (n) RETURN count(n)")
```

## 8. Performance Optimization

### 8.1 Query Optimization

**Use parameters** (prevent query compilation overhead):
```python
# Good - parameterized query
session.run("MATCH (e:Entity {name: $name}) RETURN e", name="Python")

# Bad - string interpolation
session.run(f"MATCH (e:Entity {{name: '{name}'}}) RETURN e")
```

**Limit early**:
```cypher
// Good - limit before expensive operations
MATCH (e:Entity)-[:RELATES_TO]-(related:Entity)
WITH e, related LIMIT 100
RETURN e.name, collect(related.name)

// Bad - limit after expensive operations
MATCH (e:Entity)-[:RELATES_TO]-(related:Entity)
RETURN e.name, collect(related.name)
LIMIT 100
```

**Use indexes**:
```cypher
// Good - uses index
MATCH (e:Entity {name: $name})
RETURN e

// Bad - full scan
MATCH (e:Entity)
WHERE e.name = $name
RETURN e
```

### 8.2 Batch Operations

```python
def batch_create_embeddings(chunks: List[Chunk], batch_size: int = 100):
    """Create embeddings in batches for better performance"""
    with driver.session() as session:
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            session.run("""
                UNWIND $chunks AS chunk_data
                MATCH (c:Chunk {id: chunk_data.id})
                SET c.embedding = chunk_data.embedding
            """, chunks=[{"id": c.id, "embedding": c.embedding} for c in batch])
```

### 8.3 Caching Strategy

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def get_entity_by_name(name: str) -> Optional[Entity]:
    """Cache frequent entity lookups"""
    with driver.session() as session:
        result = session.run("""
            MATCH (e:Entity {name: $name})
            RETURN e
        """, name=name)
        record = result.single()
        return Entity.from_neo4j(record["e"]) if record else None
```

## 9. Monitoring & Observability

### 9.1 Query Logging

```python
import logging

logger = logging.getLogger("neo4j.queries")

def logged_query(query: str, **params):
    """Log all Neo4j queries for debugging"""
    logger.info(f"Executing query: {query}")
    logger.debug(f"Parameters: {params}")

    start_time = time.time()
    with driver.session() as session:
        result = session.run(query, **params)
        records = list(result)

    elapsed = time.time() - start_time
    logger.info(f"Query completed in {elapsed:.3f}s, returned {len(records)} records")

    return records
```

### 9.2 Performance Metrics

```python
class Neo4jMetrics:
    """Track Neo4j performance metrics"""

    def __init__(self):
        self.query_times = []
        self.query_counts = defaultdict(int)

    def record_query(self, query_type: str, duration: float):
        self.query_times.append(duration)
        self.query_counts[query_type] += 1

    def get_statistics(self):
        return {
            "total_queries": len(self.query_times),
            "avg_query_time": statistics.mean(self.query_times) if self.query_times else 0,
            "max_query_time": max(self.query_times) if self.query_times else 0,
            "query_breakdown": dict(self.query_counts),
        }
```

## 10. Testing Strategy

### 10.1 Unit Testing with Mock Repository

```python
class MockGraphRepository(IGraphRepository):
    """In-memory mock for testing"""

    def __init__(self):
        self.documents = {}
        self.entities = {}

    def save_document(self, document: Document):
        self.documents[document.id] = document

    def search_similar(self, query_embedding: List[float], top_k: int):
        # Simple mock implementation
        return [(self.documents[list(self.documents.keys())[0]], 0.9)]

# Test
def test_graphrag_service():
    mock_repo = MockGraphRepository()
    service = GraphRAGService(graph_repo=mock_repo)
    # ... assertions
```

### 10.2 Integration Testing with Test Database

```python
@pytest.fixture(scope="session")
def neo4j_test_db():
    """Fixture for Neo4j test database"""
    driver = GraphDatabase.driver(
        "bolt://localhost:7687",
        auth=("neo4j", "test_password")
    )

    # Setup: Clear database
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")

    yield driver

    # Teardown: Clear database
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")

    driver.close()

def test_neo4j_integration(neo4j_test_db):
    repo = Neo4jGraphRepository(driver=neo4j_test_db)
    # ... integration tests
```

## 11. Deployment Considerations

### 11.1 Local Development

**Neo4j Desktop**:
- Download from neo4j.com/download
- Create local database
- Access at `bolt://localhost:7687`
- Use Neo4j Browser for visualization

**Docker**:
```bash
docker run \
  --name neo4j-graphrag \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  -e NEO4J_PLUGINS='["apoc", "graph-data-science"]' \
  neo4j:5.15
```

### 11.2 Production Deployment

**Neo4j Aura** (Managed Cloud):
- Fully managed Neo4j instance
- Automatic backups
- Scaling and monitoring included
- Connection via `neo4j+s://` protocol

**Self-Hosted**:
- Deploy on VPS/cloud VM
- Configure SSL/TLS
- Set up backups
- Monitor with Neo4j Operations Manager

## 12. Security

### 12.1 Authentication

```python
# Use environment variables for credentials
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

driver = GraphDatabase.driver(
    NEO4J_URI,
    auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
)
```

### 12.2 Query Injection Prevention

```python
# Good - parameterized queries
session.run("MATCH (e:Entity {name: $name}) RETURN e", name=user_input)

# Bad - string interpolation (vulnerable to injection)
session.run(f"MATCH (e:Entity {{name: '{user_input}'}}) RETURN e")
```

### 12.3 Access Control

```cypher
-- Create read-only user for application
CREATE USER graphrag_app SET PASSWORD 'secure_password';
GRANT TRAVERSE ON GRAPH neo4j NODES * TO graphrag_app;
GRANT READ {*} ON GRAPH neo4j NODES * TO graphrag_app;
```

## 13. Conclusion

This Neo4j integration strategy provides:
- **Clean Architecture**: Repository pattern with Anti-Corruption Layer
- **Performance**: Optimized indexes and query patterns
- **Scalability**: Connection pooling and batch operations
- **Maintainability**: Clear separation of concerns
- **Testability**: Mock repositories for unit tests

The dual-graph architecture (Neo4j for knowledge + LangGraph for workflow) enables powerful GraphRAG capabilities while maintaining clean, testable code.

---

**Document Version**: 1.0
**Last Updated**: 2025-12-07
