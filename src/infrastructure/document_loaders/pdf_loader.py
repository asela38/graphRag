"""
PDF Document Loader

Loads PDF files and extracts text content.
"""

import logging
from pathlib import Path
from typing import Optional

from PyPDF2 import PdfReader

from ...domain.entities import Document
from ...domain.enums import SourceType
from .base_loader import BaseDocumentLoader


logger = logging.getLogger(__name__)


class PDFLoader(BaseDocumentLoader):
    """
    Loader for PDF documents.

    Uses PyPDF2 to extract text from PDF files.
    """

    async def load(self, source: str, **kwargs) -> Document:
        """
        Load a PDF document.

        Args:
            source: Path to PDF file
            **kwargs: Additional parameters (unused)

        Returns:
            Document entity with extracted text

        Raises:
            ValueError: If PDF cannot be loaded or is empty
        """
        file_path = Path(source)

        if not file_path.exists():
            raise ValueError(f"PDF file not found: {source}")

        if not file_path.suffix.lower() == ".pdf":
            raise ValueError(f"Not a PDF file: {source}")

        try:
            # Extract text from PDF
            reader = PdfReader(str(file_path))

            # Extract text from all pages
            text_parts = []
            page_metadata = []

            for page_num, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
                    page_metadata.append({
                        "page": page_num,
                        "char_count": len(page_text),
                    })

            content = "\n\n".join(text_parts)

            if not content.strip():
                raise ValueError(f"PDF contains no extractable text: {source}")

            # Create document
            document = Document.create(
                content=content,
                source_type=SourceType.PDF,
                chunk_count=self._estimate_chunk_count(content),
                filename=file_path.name,
                metadata={
                    "page_count": len(reader.pages),
                    "pages": page_metadata,
                    "file_path": str(file_path),
                },
            )

            logger.info(f"Loaded PDF: {file_path.name} ({len(reader.pages)} pages, "
                       f"{len(content)} chars)")

            return document

        except Exception as e:
            logger.error(f"Failed to load PDF {source}: {e}")
            raise ValueError(f"Failed to load PDF: {e}")

    def get_source_type(self) -> SourceType:
        """Get source type"""
        return SourceType.PDF
