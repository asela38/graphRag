"""
Configuration Module

Loads configuration from environment variables with sensible defaults.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv


# Load .env file if it exists
load_dotenv()


@dataclass
class Neo4jConfig:
    """Neo4j database configuration"""
    uri: str
    username: str
    password: str
    max_connection_pool_size: int = 50
    connection_timeout: float = 30.0


@dataclass
class OpenAIConfig:
    """OpenAI API configuration"""
    api_key: str
    embedding_model: str = "text-embedding-3-small"
    chat_model: str = "gpt-4"
    temperature: float = 0.0


@dataclass
class DocumentProcessingConfig:
    """Document processing configuration"""
    chunk_size: int = 1000
    chunk_overlap: int = 200
    retrieval_limit: int = 5


@dataclass
class StorageConfig:
    """File storage configuration"""
    chat_sessions_dir: str = "data/chat_sessions"
    documents_dir: str = "data/documents"


@dataclass
class AppConfig:
    """Application configuration"""
    neo4j: Neo4jConfig
    openai: OpenAIConfig
    document_processing: DocumentProcessingConfig
    storage: StorageConfig


def load_config() -> AppConfig:
    """
    Load configuration from environment variables.

    Returns:
        AppConfig instance

    Raises:
        ValueError: If required environment variables are missing
    """
    # Required environment variables
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        raise ValueError("OPENAI_API_KEY environment variable is required")

    # Neo4j configuration
    neo4j_config = Neo4jConfig(
        uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        username=os.getenv("NEO4J_USERNAME", "neo4j"),
        password=os.getenv("NEO4J_PASSWORD", "password"),
        max_connection_pool_size=int(os.getenv("NEO4J_MAX_POOL_SIZE", "50")),
        connection_timeout=float(os.getenv("NEO4J_TIMEOUT", "30.0")),
    )

    # OpenAI configuration
    openai_config = OpenAIConfig(
        api_key=openai_api_key,
        embedding_model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
        chat_model=os.getenv("OPENAI_CHAT_MODEL", "gpt-4"),
        temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.0")),
    )

    # Document processing configuration
    doc_processing_config = DocumentProcessingConfig(
        chunk_size=int(os.getenv("CHUNK_SIZE", "1000")),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "200")),
        retrieval_limit=int(os.getenv("RETRIEVAL_LIMIT", "5")),
    )

    # Storage configuration
    storage_config = StorageConfig(
        chat_sessions_dir=os.getenv("CHAT_SESSIONS_DIR", "data/chat_sessions"),
        documents_dir=os.getenv("DOCUMENTS_DIR", "data/documents"),
    )

    # Create storage directories
    Path(storage_config.chat_sessions_dir).mkdir(parents=True, exist_ok=True)
    Path(storage_config.documents_dir).mkdir(parents=True, exist_ok=True)

    return AppConfig(
        neo4j=neo4j_config,
        openai=openai_config,
        document_processing=doc_processing_config,
        storage=storage_config,
    )
