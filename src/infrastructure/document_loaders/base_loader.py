"""
Base Document Loader

Abstract base class for document loaders.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any

from ...domain.entities import Document
from ...domain.enums import SourceType


class BaseDocumentLoader(ABC):
    """
    Abstract base class for document loaders.

    Each loader handles a specific file type (PDF, text, etc.)
    """

    @abstractmethod
    async def load(self, source: str, **kwargs) -> Document:
        """
        Load a document from source.

        Args:
            source: Source path or content
            **kwargs: Additional loader-specific parameters

        Returns:
            Document entity

        Raises:
            ValueError: If document cannot be loaded
        """
        pass

    @abstractmethod
    def get_source_type(self) -> SourceType:
        """
        Get the source type this loader handles.

        Returns:
            SourceType enum value
        """
        pass

    def _estimate_chunk_count(self, content: str, chunk_size: int = 1000) -> int:
        """
        Estimate number of chunks for a document.

        Args:
            content: Document content
            chunk_size: Target chunk size in characters

        Returns:
            Estimated chunk count
        """
        return max(1, len(content) // chunk_size)
