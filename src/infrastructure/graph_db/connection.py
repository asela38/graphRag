"""
Neo4j Connection Manager

Manages connection pool to Neo4j database with proper lifecycle management.
"""

import logging
from typing import Optional
from contextlib import asynccontextmanager

from neo4j import AsyncGraphDatabase, AsyncDriver, AsyncSession
from neo4j.exceptions import ServiceUnavailable, AuthError


logger = logging.getLogger(__name__)


class Neo4jConnection:
    """
    Neo4j connection manager with connection pooling.

    This class manages the Neo4j driver lifecycle and provides
    session management with proper resource cleanup.

    Usage:
        connection = Neo4jConnection(uri, username, password)
        await connection.connect()

        async with connection.session() as session:
            result = await session.run("MATCH (n) RETURN n")

        await connection.close()
    """

    def __init__(
        self,
        uri: str,
        username: str,
        password: str,
        max_connection_pool_size: int = 50,
        connection_timeout: float = 30.0,
    ):
        """
        Initialize Neo4j connection.

        Args:
            uri: Neo4j URI (e.g., "bolt://localhost:7687")
            username: Database username
            password: Database password
            max_connection_pool_size: Maximum connection pool size
            connection_timeout: Connection timeout in seconds
        """
        self.uri = uri
        self.username = username
        self.password = password
        self.max_connection_pool_size = max_connection_pool_size
        self.connection_timeout = connection_timeout

        self._driver: Optional[AsyncDriver] = None
        self._is_connected = False

    async def connect(self) -> None:
        """
        Establish connection to Neo4j.

        Raises:
            ServiceUnavailable: If cannot connect to Neo4j
            AuthError: If authentication fails
        """
        if self._is_connected:
            logger.warning("Already connected to Neo4j")
            return

        try:
            logger.info(f"Connecting to Neo4j at {self.uri}")

            self._driver = AsyncGraphDatabase.driver(
                self.uri,
                auth=(self.username, self.password),
                max_connection_pool_size=self.max_connection_pool_size,
                connection_timeout=self.connection_timeout,
            )

            # Verify connectivity
            await self._driver.verify_connectivity()

            self._is_connected = True
            logger.info("Successfully connected to Neo4j")

        except AuthError as e:
            logger.error(f"Authentication failed: {e}")
            raise

        except ServiceUnavailable as e:
            logger.error(f"Neo4j service unavailable: {e}")
            raise

        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise

    async def close(self) -> None:
        """Close connection to Neo4j"""
        if not self._is_connected:
            logger.warning("Not connected to Neo4j")
            return

        if self._driver:
            logger.info("Closing Neo4j connection")
            await self._driver.close()
            self._driver = None
            self._is_connected = False
            logger.info("Neo4j connection closed")

    @asynccontextmanager
    async def session(self, database: Optional[str] = None):
        """
        Context manager for Neo4j sessions.

        Ensures proper session cleanup even if errors occur.

        Args:
            database: Optional database name (for multi-database setups)

        Yields:
            AsyncSession

        Example:
            async with connection.session() as session:
                result = await session.run("MATCH (n) RETURN n")
        """
        if not self._is_connected or not self._driver:
            raise RuntimeError("Not connected to Neo4j. Call connect() first.")

        session = self._driver.session(database=database)
        try:
            yield session
        finally:
            await session.close()

    async def verify_connectivity(self) -> bool:
        """
        Verify Neo4j connection is working.

        Returns:
            True if connection is working, False otherwise
        """
        if not self._is_connected or not self._driver:
            return False

        try:
            await self._driver.verify_connectivity()
            return True
        except Exception as e:
            logger.error(f"Connectivity check failed: {e}")
            return False

    async def execute_query(
        self,
        query: str,
        parameters: Optional[dict] = None,
        database: Optional[str] = None,
    ) -> list:
        """
        Execute a Cypher query and return results.

        Args:
            query: Cypher query string
            parameters: Optional query parameters
            database: Optional database name

        Returns:
            List of result records

        Example:
            results = await connection.execute_query(
                "MATCH (n:Person {name: $name}) RETURN n",
                parameters={"name": "Alice"}
            )
        """
        if not self._is_connected or not self._driver:
            raise RuntimeError("Not connected to Neo4j. Call connect() first.")

        async with self.session(database=database) as session:
            result = await session.run(query, parameters or {})
            records = await result.data()
            return records

    async def execute_write(
        self,
        query: str,
        parameters: Optional[dict] = None,
        database: Optional[str] = None,
    ) -> dict:
        """
        Execute a write query (CREATE, UPDATE, DELETE).

        Args:
            query: Cypher query string
            parameters: Optional query parameters
            database: Optional database name

        Returns:
            Query summary statistics

        Example:
            summary = await connection.execute_write(
                "CREATE (n:Person {name: $name})",
                parameters={"name": "Bob"}
            )
        """
        if not self._is_connected or not self._driver:
            raise RuntimeError("Not connected to Neo4j. Call connect() first.")

        async with self.session(database=database) as session:
            result = await session.run(query, parameters or {})
            await result.consume()
            return result.consume()

    @property
    def is_connected(self) -> bool:
        """Check if connected to Neo4j"""
        return self._is_connected

    async def __aenter__(self):
        """Async context manager entry"""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()
