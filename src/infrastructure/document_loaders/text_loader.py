"""
Text Document Loader

Loads plain text files and clipboard content.
"""

import logging
from pathlib import Path
from typing import Optional

from ...domain.entities import Document
from ...domain.enums import SourceType
from .base_loader import BaseDocumentLoader


logger = logging.getLogger(__name__)


class TextLoader(BaseDocumentLoader):
    """
    Loader for plain text documents.

    Supports:
    - Text files (.txt, .md, etc.)
    - Clipboard content (direct text input)
    """

    def __init__(self, encoding: str = "utf-8"):
        """
        Initialize text loader.

        Args:
            encoding: Text encoding (default: utf-8)
        """
        self.encoding = encoding

    async def load(self, source: str, source_type: Optional[SourceType] = None, **kwargs) -> Document:
        """
        Load a text document.

        Args:
            source: Path to text file or direct text content
            source_type: Optional source type (TEXT_FILE or CLIPBOARD)
            **kwargs: Additional parameters

        Returns:
            Document entity

        Raises:
            ValueError: If document cannot be loaded
        """
        # Determine if source is a file path or direct content
        is_file = Path(source).exists() if len(source) < 500 else False

        if is_file:
            return await self._load_from_file(source)
        else:
            return await self._load_from_clipboard(source)

    async def _load_from_file(self, file_path: str) -> Document:
        """
        Load text from file.

        Args:
            file_path: Path to text file

        Returns:
            Document entity
        """
        path = Path(file_path)

        if not path.exists():
            raise ValueError(f"Text file not found: {file_path}")

        try:
            # Read file content
            with open(path, 'r', encoding=self.encoding) as f:
                content = f.read()

            if not content.strip():
                raise ValueError(f"Text file is empty: {file_path}")

            # Create document
            document = Document.create(
                content=content,
                source_type=SourceType.TEXT_FILE,
                chunk_count=self._estimate_chunk_count(content),
                filename=path.name,
                metadata={
                    "file_path": str(path),
                    "file_size": path.stat().st_size,
                    "encoding": self.encoding,
                },
            )

            logger.info(f"Loaded text file: {path.name} ({len(content)} chars)")

            return document

        except UnicodeDecodeError as e:
            logger.error(f"Encoding error reading {file_path}: {e}")
            raise ValueError(f"Cannot decode file with {self.encoding} encoding. "
                           f"Try a different encoding.")

        except Exception as e:
            logger.error(f"Failed to load text file {file_path}: {e}")
            raise ValueError(f"Failed to load text file: {e}")

    async def _load_from_clipboard(self, content: str) -> Document:
        """
        Load text from clipboard/direct input.

        Args:
            content: Text content

        Returns:
            Document entity
        """
        if not content.strip():
            raise ValueError("Clipboard content is empty")

        # Create document
        document = Document.create(
            content=content,
            source_type=SourceType.CLIPBOARD,
            chunk_count=self._estimate_chunk_count(content),
            filename=None,
            metadata={
                "content_length": len(content),
            },
        )

        logger.info(f"Loaded clipboard content ({len(content)} chars)")

        return document

    def get_source_type(self) -> SourceType:
        """Get source type"""
        return SourceType.TEXT_FILE
