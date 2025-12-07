"""
Neo4j Schema Initialization

Creates indexes, constraints, and vector indexes for optimal performance.
"""

import logging
from typing import List

from .connection import Neo4jConnection


logger = logging.getLogger(__name__)


async def initialize_schema(connection: Neo4jConnection) -> None:
    """
    Initialize Neo4j schema with indexes and constraints.

    Creates:
    - Unique constraints on node IDs
    - Property indexes for common queries
    - Vector indexes for similarity search
    - Full-text indexes for keyword search

    Args:
        connection: Neo4jConnection instance
    """
    if not connection.is_connected:
        raise RuntimeError("Connection must be established before initializing schema")

    logger.info("Initializing Neo4j schema...")

    # Create constraints
    await _create_constraints(connection)

    # Create property indexes
    await _create_property_indexes(connection)

    # Create vector indexes
    await _create_vector_indexes(connection)

    # Create full-text indexes
    await _create_fulltext_indexes(connection)

    logger.info("Neo4j schema initialization complete")


async def _create_constraints(connection: Neo4jConnection) -> None:
    """
    Create uniqueness constraints.

    Constraints ensure data integrity and improve query performance.
    """
    logger.info("Creating constraints...")

    constraints = [
        # Document node: unique ID
        "CREATE CONSTRAINT document_id IF NOT EXISTS FOR (d:Document) REQUIRE d.id IS UNIQUE",

        # Chunk node: unique ID
        "CREATE CONSTRAINT chunk_id IF NOT EXISTS FOR (c:Chunk) REQUIRE c.id IS UNIQUE",

        # Entity node: unique ID
        "CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE",

        # Entity node: unique name (for merging)
        "CREATE CONSTRAINT entity_name IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE",
    ]

    for constraint in constraints:
        try:
            await connection.execute_write(constraint)
            logger.info(f"Created constraint: {constraint[:50]}...")
        except Exception as e:
            # Constraint might already exist
            logger.debug(f"Constraint creation skipped or failed: {e}")


async def _create_property_indexes(connection: Neo4jConnection) -> None:
    """
    Create property indexes for fast lookups.

    Indexes speed up queries that filter by these properties.
    """
    logger.info("Creating property indexes...")

    indexes = [
        # Document indexes
        "CREATE INDEX document_created_at IF NOT EXISTS FOR (d:Document) ON (d.created_at)",
        "CREATE INDEX document_source_type IF NOT EXISTS FOR (d:Document) ON (d.source_type)",

        # Chunk indexes
        "CREATE INDEX chunk_parent_doc IF NOT EXISTS FOR (c:Chunk) ON (c.parent_document_id)",
        "CREATE INDEX chunk_index IF NOT EXISTS FOR (c:Chunk) ON (c.chunk_index)",

        # Entity indexes
        "CREATE INDEX entity_type IF NOT EXISTS FOR (e:Entity) ON (e.entity_type)",
        "CREATE INDEX entity_confidence IF NOT EXISTS FOR (e:Entity) ON (e.confidence_score)",
    ]

    for index in indexes:
        try:
            await connection.execute_write(index)
            logger.info(f"Created index: {index[:50]}...")
        except Exception as e:
            logger.debug(f"Index creation skipped or failed: {e}")


async def _create_vector_indexes(connection: Neo4jConnection) -> None:
    """
    Create vector indexes for similarity search.

    Vector indexes enable efficient cosine similarity search on embeddings.
    """
    logger.info("Creating vector indexes...")

    # Neo4j 5.x vector index syntax
    vector_indexes = [
        # Chunk embeddings (1536 dimensions for OpenAI text-embedding-3-small)
        """
        CREATE VECTOR INDEX chunk_embedding IF NOT EXISTS
        FOR (c:Chunk)
        ON c.embedding
        OPTIONS {
            indexConfig: {
                `vector.dimensions`: 1536,
                `vector.similarity_function`: 'cosine'
            }
        }
        """,

        # Entity embeddings (optional, for entity similarity)
        """
        CREATE VECTOR INDEX entity_embedding IF NOT EXISTS
        FOR (e:Entity)
        ON e.embedding
        OPTIONS {
            indexConfig: {
                `vector.dimensions`: 1536,
                `vector.similarity_function`: 'cosine'
            }
        }
        """,
    ]

    for index in vector_indexes:
        try:
            await connection.execute_write(index)
            logger.info("Created vector index")
        except Exception as e:
            # Vector indexes might not be supported in older Neo4j versions
            logger.warning(f"Vector index creation failed: {e}")
            logger.warning("Vector search may not be available. Upgrade to Neo4j 5.x for vector support.")


async def _create_fulltext_indexes(connection: Neo4jConnection) -> None:
    """
    Create full-text indexes for keyword search.

    Full-text indexes enable fast text search across document content.
    """
    logger.info("Creating full-text indexes...")

    fulltext_indexes = [
        # Chunk content full-text search
        """
        CREATE FULLTEXT INDEX chunk_content IF NOT EXISTS
        FOR (c:Chunk)
        ON EACH [c.content]
        """,

        # Entity name and description search
        """
        CREATE FULLTEXT INDEX entity_text IF NOT EXISTS
        FOR (e:Entity)
        ON EACH [e.name, e.description]
        """,
    ]

    for index in fulltext_indexes:
        try:
            await connection.execute_write(index)
            logger.info("Created full-text index")
        except Exception as e:
            logger.debug(f"Full-text index creation skipped or failed: {e}")


async def drop_all_indexes(connection: Neo4jConnection) -> None:
    """
    Drop all indexes (useful for testing or reset).

    WARNING: This will drop all indexes and constraints!

    Args:
        connection: Neo4jConnection instance
    """
    logger.warning("Dropping all indexes and constraints...")

    # Get all constraints
    result = await connection.execute_query("SHOW CONSTRAINTS")
    for record in result:
        constraint_name = record.get("name")
        if constraint_name:
            try:
                await connection.execute_write(f"DROP CONSTRAINT {constraint_name}")
                logger.info(f"Dropped constraint: {constraint_name}")
            except Exception as e:
                logger.error(f"Failed to drop constraint {constraint_name}: {e}")

    # Get all indexes
    result = await connection.execute_query("SHOW INDEXES")
    for record in result:
        index_name = record.get("name")
        if index_name:
            try:
                await connection.execute_write(f"DROP INDEX {index_name}")
                logger.info(f"Dropped index: {index_name}")
            except Exception as e:
                logger.error(f"Failed to drop index {index_name}: {e}")

    logger.info("All indexes and constraints dropped")


async def verify_schema(connection: Neo4jConnection) -> dict:
    """
    Verify schema is properly initialized.

    Returns:
        Dict with schema information (constraints, indexes, etc.)
    """
    logger.info("Verifying schema...")

    schema_info = {
        "constraints": [],
        "property_indexes": [],
        "vector_indexes": [],
        "fulltext_indexes": [],
    }

    # Get constraints
    result = await connection.execute_query("SHOW CONSTRAINTS")
    schema_info["constraints"] = [
        {
            "name": record.get("name"),
            "type": record.get("type"),
            "entityType": record.get("entityType"),
        }
        for record in result
    ]

    # Get indexes
    result = await connection.execute_query("SHOW INDEXES")
    for record in result:
        index_type = record.get("type", "")
        index_info = {
            "name": record.get("name"),
            "type": index_type,
            "state": record.get("state"),
        }

        if "VECTOR" in index_type.upper():
            schema_info["vector_indexes"].append(index_info)
        elif "FULLTEXT" in index_type.upper():
            schema_info["fulltext_indexes"].append(index_info)
        else:
            schema_info["property_indexes"].append(index_info)

    logger.info(f"Schema verification complete: {len(schema_info['constraints'])} constraints, "
                f"{len(schema_info['property_indexes'])} property indexes, "
                f"{len(schema_info['vector_indexes'])} vector indexes, "
                f"{len(schema_info['fulltext_indexes'])} fulltext indexes")

    return schema_info
