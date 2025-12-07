"""
Domain Layer - Core Business Logic

This layer contains the core business entities, value objects, and repository
interfaces. It has no dependencies on infrastructure or external frameworks.
"""

__version__ = "1.0.0"

# Entities
from .entities import Document, Entity, Chunk, ChatSession, Message

# Value Objects
from .value_objects import GraphTriplet, Relationship, VectorEmbedding, RetrievalContext

# Enumerations
from .enums import SourceType, EntityType, RelationType, MessageRole, RetrievalMethod

# Repository Interfaces
from .repositories import IGraphRepository, ILLMService, IChatRepository, IDocumentRepository

__all__ = [
    # Entities
    "Document",
    "Entity",
    "Chunk",
    "ChatSession",
    "Message",
    # Value Objects
    "GraphTriplet",
    "Relationship",
    "VectorEmbedding",
    "RetrievalContext",
    # Enumerations
    "SourceType",
    "EntityType",
    "RelationType",
    "MessageRole",
    "RetrievalMethod",
    # Repository Interfaces
    "IGraphRepository",
    "ILLMService",
    "IChatRepository",
    "IDocumentRepository",
]
