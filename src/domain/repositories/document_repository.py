"""
Document Repository Interface

Defines the contract for storing and retrieving documents.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any

from ..entities import Document
from ..enums import SourceType


class IDocumentRepository(ABC):
    """
    Interface for document persistence.

    This abstracts the storage mechanism (file system, database, etc.)
    from the domain logic.

    Responsibilities:
    - Save/load documents
    - Track document metadata
    - Manage document lifecycle
    """

    @abstractmethod
    async def save_document(self, document: Document) -> None:
        """
        Save a document.

        If document already exists (by ID), it should be updated.

        Args:
            document: Document to save
        """
        pass

    @abstractmethod
    async def get_document_by_id(self, document_id: str) -> Optional[Document]:
        """
        Retrieve a document by ID.

        Args:
            document_id: Document ID

        Returns:
            Document if found, None otherwise
        """
        pass

    @abstractmethod
    async def list_documents(
        self,
        limit: int = 20,
        offset: int = 0,
        source_type: Optional[SourceType] = None,
    ) -> List[Document]:
        """
        List documents.

        Returns documents sorted by created_at (newest first).

        Args:
            limit: Maximum number of documents to return
            offset: Offset for pagination
            source_type: Optional filter by source type

        Returns:
            List of Documents
        """
        pass

    @abstractmethod
    async def delete_document(self, document_id: str) -> None:
        """
        Delete a document.

        This should also trigger deletion of associated chunks and
        graph data.

        Args:
            document_id: Document ID to delete
        """
        pass

    @abstractmethod
    async def search_documents(
        self,
        query: str,
        limit: int = 10,
    ) -> List[Document]:
        """
        Search documents by content or filename.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of matching Documents
        """
        pass

    @abstractmethod
    async def get_document_count(self) -> int:
        """
        Get total number of documents.

        Returns:
            Document count
        """
        pass

    @abstractmethod
    async def get_documents_by_source_type(
        self,
        source_type: SourceType,
    ) -> List[Document]:
        """
        Get all documents of a specific source type.

        Args:
            source_type: Source type to filter by

        Returns:
            List of Documents
        """
        pass

    @abstractmethod
    async def get_document_statistics(self) -> Dict[str, Any]:
        """
        Get document statistics.

        Returns:
            Dict with stats like total count, count by type, total size, etc.
        """
        pass

    @abstractmethod
    async def update_document_metadata(
        self,
        document_id: str,
        metadata: Dict[str, Any],
    ) -> None:
        """
        Update document metadata.

        Args:
            document_id: Document ID
            metadata: Metadata to update/merge

        Raises:
            ValueError: If document not found
        """
        pass
