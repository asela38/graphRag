"""Domain repository interfaces"""

from .graph_repository import IGraphRepository
from .llm_service import ILLMService
from .chat_repository import IChatRepository
from .document_repository import IDocumentRepository

__all__ = [
    "IGraphRepository",
    "ILLMService",
    "IChatRepository",
    "IDocumentRepository",
]
