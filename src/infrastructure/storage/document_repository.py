"""
File-based Document Repository Implementation

Stores documents as JSON files in a directory.
"""

import json
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any

from ...domain.entities import Document
from ...domain.enums import SourceType
from ...domain.repositories import IDocumentRepository


logger = logging.getLogger(__name__)


class FileDocumentRepository(IDocumentRepository):
    """
    File-based implementation of document repository.

    Stores each document as a separate JSON file.
    """

    def __init__(self, storage_dir: str = "data/documents"):
        """
        Initialize file-based document repository.

        Args:
            storage_dir: Directory to store document files
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"File document repository initialized at {self.storage_dir}")

    def _get_document_path(self, document_id: str) -> Path:
        """Get file path for a document"""
        return self.storage_dir / f"{document_id}.json"

    async def save_document(self, document: Document) -> None:
        """Save a document to file"""
        document_path = self._get_document_path(document.id)

        try:
            # Validate before saving
            document.validate()

            # Convert to dict and save
            document_data = document.to_dict()

            with open(document_path, 'w', encoding='utf-8') as f:
                json.dump(document_data, f, indent=2, ensure_ascii=False)

            logger.debug(f"Saved document: {document.id}")

        except Exception as e:
            logger.error(f"Failed to save document {document.id}: {e}")
            raise

    async def get_document_by_id(self, document_id: str) -> Optional[Document]:
        """Retrieve a document by ID"""
        document_path = self._get_document_path(document_id)

        if not document_path.exists():
            return None

        try:
            with open(document_path, 'r', encoding='utf-8') as f:
                document_data = json.load(f)

            document = Document.from_dict(document_data)
            return document

        except Exception as e:
            logger.error(f"Failed to load document {document_id}: {e}")
            return None

    async def list_documents(
        self,
        limit: int = 20,
        offset: int = 0,
        source_type: Optional[SourceType] = None,
    ) -> List[Document]:
        """List documents"""
        # Get all document files
        document_files = list(self.storage_dir.glob("*.json"))

        # Sort by modification time (newest first)
        document_files.sort(key=lambda p: p.stat().st_mtime, reverse=True)

        # Load and filter documents
        documents = []
        for document_file in document_files:
            try:
                with open(document_file, 'r', encoding='utf-8') as f:
                    document_data = json.load(f)

                # Filter by source type if specified
                if source_type:
                    if document_data.get("source_type") != source_type.value:
                        continue

                document = Document.from_dict(document_data)
                documents.append(document)

            except Exception as e:
                logger.warning(f"Failed to load document {document_file}: {e}")
                continue

        # Apply pagination
        documents = documents[offset:offset + limit]

        logger.debug(f"Listed {len(documents)} documents")
        return documents

    async def delete_document(self, document_id: str) -> None:
        """Delete a document"""
        document_path = self._get_document_path(document_id)

        if not document_path.exists():
            logger.warning(f"Document {document_id} not found for deletion")
            return

        try:
            document_path.unlink()
            logger.info(f"Deleted document: {document_id}")

        except Exception as e:
            logger.error(f"Failed to delete document {document_id}: {e}")
            raise

    async def search_documents(
        self,
        query: str,
        limit: int = 10,
    ) -> List[Document]:
        """Search documents by content or filename"""
        query_lower = query.lower()
        matching_documents = []

        # Search through all documents
        for document_file in self.storage_dir.glob("*.json"):
            try:
                with open(document_file, 'r', encoding='utf-8') as f:
                    document_data = json.load(f)

                # Search in filename
                filename = document_data.get("filename", "").lower()
                if filename and query_lower in filename:
                    document = Document.from_dict(document_data)
                    matching_documents.append(document)
                    continue

                # Search in content
                content = document_data.get("content", "").lower()
                if query_lower in content:
                    document = Document.from_dict(document_data)
                    matching_documents.append(document)

            except Exception as e:
                logger.warning(f"Failed to search in document {document_file}: {e}")
                continue

            # Stop if we have enough results
            if len(matching_documents) >= limit:
                break

        logger.debug(f"Found {len(matching_documents)} documents matching '{query}'")
        return matching_documents[:limit]

    async def get_document_count(self) -> int:
        """Get total number of documents"""
        document_files = list(self.storage_dir.glob("*.json"))
        return len(document_files)

    async def get_documents_by_source_type(
        self,
        source_type: SourceType,
    ) -> List[Document]:
        """Get all documents of a specific source type"""
        documents = []

        for document_file in self.storage_dir.glob("*.json"):
            try:
                with open(document_file, 'r', encoding='utf-8') as f:
                    document_data = json.load(f)

                if document_data.get("source_type") == source_type.value:
                    document = Document.from_dict(document_data)
                    documents.append(document)

            except Exception as e:
                logger.warning(f"Failed to load document {document_file}: {e}")
                continue

        logger.debug(f"Found {len(documents)} documents of type {source_type.value}")
        return documents

    async def get_document_statistics(self) -> Dict[str, Any]:
        """Get document statistics"""
        stats = {
            "total_count": 0,
            "by_source_type": {},
            "total_size_bytes": 0,
        }

        for document_file in self.storage_dir.glob("*.json"):
            try:
                with open(document_file, 'r', encoding='utf-8') as f:
                    document_data = json.load(f)

                stats["total_count"] += 1

                # Count by source type
                source_type = document_data.get("source_type", "unknown")
                stats["by_source_type"][source_type] = stats["by_source_type"].get(source_type, 0) + 1

                # Add file size
                stats["total_size_bytes"] += document_file.stat().st_size

            except Exception as e:
                logger.warning(f"Failed to process document {document_file}: {e}")
                continue

        logger.debug(f"Document statistics: {stats}")
        return stats

    async def update_document_metadata(
        self,
        document_id: str,
        metadata: Dict[str, Any],
    ) -> None:
        """Update document metadata"""
        document = await self.get_document_by_id(document_id)

        if not document:
            raise ValueError(f"Document {document_id} not found")

        # Merge metadata
        document.metadata.update(metadata)

        # Save updated document
        await self.save_document(document)

        logger.debug(f"Updated metadata for document {document_id}")
