"""
Domain Type Enumerations

These enumerations define the valid types for various domain concepts.
They are used throughout the domain layer to ensure type safety and
consistency.
"""

from enum import Enum


class SourceType(Enum):
    """Types of document sources"""
    PDF = "pdf"
    TEXT_FILE = "text_file"
    CLIPBOARD = "clipboard"
    WEB = "web"


class EntityType(Enum):
    """Types of entities that can be extracted from documents"""
    PERSON = "person"
    ORGANIZATION = "organization"
    CONCEPT = "concept"
    TECHNOLOGY = "technology"
    LOCATION = "location"
    EVENT = "event"
    PRODUCT = "product"
    OTHER = "other"


class RelationType(Enum):
    """Types of relationships between entities"""
    RELATES_TO = "relates_to"
    USES = "uses"
    USED_FOR = "used_for"
    PART_OF = "part_of"
    DEPENDS_ON = "depends_on"
    SIMILAR_TO = "similar_to"
    CAUSES = "causes"
    CREATED_BY = "created_by"
    MENTIONS = "mentions"
    CONTRADICTS = "contradicts"
    SUPPORTS = "supports"


class MessageRole(Enum):
    """Roles in a chat conversation"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class RetrievalMethod(Enum):
    """Methods used for retrieving context"""
    VECTOR_SEARCH = "vector_search"
    GRAPH_TRAVERSAL = "graph_traversal"
    KEYWORD_SEARCH = "keyword_search"
    HYBRID = "hybrid"
