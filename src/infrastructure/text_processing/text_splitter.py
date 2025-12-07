"""
Recursive Text Splitter

Splits text into chunks while preserving semantic boundaries.
"""

import logging
from typing import List

from ...domain.entities import Chunk


logger = logging.getLogger(__name__)


class RecursiveTextSplitter:
    """
    Recursive text splitter that tries to split on semantic boundaries.

    Splitting hierarchy (tries in order):
    1. Double newline (paragraph breaks)
    2. Single newline (line breaks)
    3. Period + space (sentences)
    4. Comma + space
    5. Space (words)
    6. Character-level (last resort)

    This preserves semantic coherence better than simple character splitting.
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        separators: List[str] = None,
    ):
        """
        Initialize text splitter.

        Args:
            chunk_size: Target chunk size in characters
            chunk_overlap: Overlap between chunks (for context preservation)
            separators: Custom separators (default: semantic hierarchy)
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        # Default semantic separators (in order of preference)
        self.separators = separators or [
            "\n\n",  # Paragraph breaks
            "\n",    # Line breaks
            ". ",    # Sentences
            ", ",    # Clauses
            " ",     # Words
            "",      # Characters
        ]

        logger.info(f"Text splitter initialized: chunk_size={chunk_size}, "
                   f"overlap={chunk_overlap}")

    def split_text(self, text: str) -> List[str]:
        """
        Split text into chunks.

        Args:
            text: Text to split

        Returns:
            List of text chunks
        """
        if not text:
            return []

        # If text is smaller than chunk size, return as-is
        if len(text) <= self.chunk_size:
            return [text]

        return self._split_recursive(text, self.separators)

    def _split_recursive(self, text: str, separators: List[str]) -> List[str]:
        """
        Recursively split text using separators.

        Args:
            text: Text to split
            separators: List of separators to try

        Returns:
            List of text chunks
        """
        if not separators:
            # No more separators, split by character
            return self._split_by_characters(text)

        separator = separators[0]
        remaining_separators = separators[1:]

        if separator == "":
            # Character-level splitting
            return self._split_by_characters(text)

        # Split by current separator
        splits = text.split(separator)

        # Merge splits into chunks
        chunks = []
        current_chunk = ""

        for split in splits:
            # Add separator back (except for last split)
            split_with_sep = split + separator if split != splits[-1] else split

            # Check if adding this split would exceed chunk size
            if len(current_chunk) + len(split_with_sep) <= self.chunk_size:
                current_chunk += split_with_sep
            else:
                # Current chunk is full
                if current_chunk:
                    chunks.append(current_chunk)

                # Start new chunk with overlap
                if self.chunk_overlap > 0 and current_chunk:
                    # Take last overlap characters from previous chunk
                    overlap_text = current_chunk[-self.chunk_overlap:]
                    current_chunk = overlap_text + split_with_sep
                else:
                    current_chunk = split_with_sep

                # If even a single split is too large, use next separator
                if len(split_with_sep) > self.chunk_size:
                    if current_chunk and current_chunk != split_with_sep:
                        chunks.append(current_chunk[:-len(split_with_sep)])

                    # Recursively split the large piece
                    sub_chunks = self._split_recursive(split_with_sep, remaining_separators)
                    chunks.extend(sub_chunks)
                    current_chunk = ""

        # Add last chunk
        if current_chunk:
            chunks.append(current_chunk)

        return chunks

    def _split_by_characters(self, text: str) -> List[str]:
        """
        Split text by characters (last resort).

        Args:
            text: Text to split

        Returns:
            List of character-based chunks
        """
        chunks = []
        start = 0

        while start < len(text):
            end = start + self.chunk_size
            chunk = text[start:end]
            chunks.append(chunk)

            # Move start forward, accounting for overlap
            start = end - self.chunk_overlap if self.chunk_overlap > 0 else end

        return chunks

    def create_chunks(
        self,
        text: str,
        parent_document_id: str,
    ) -> List[Chunk]:
        """
        Split text and create Chunk entities.

        Args:
            text: Text to split
            parent_document_id: ID of parent document

        Returns:
            List of Chunk entities
        """
        text_chunks = self.split_text(text)

        chunks = []
        for i, chunk_text in enumerate(text_chunks):
            chunk = Chunk.create(
                content=chunk_text,
                chunk_index=i,
                parent_document_id=parent_document_id,
                metadata={
                    "position": f"{i+1}/{len(text_chunks)}",
                    "splitter": "recursive",
                },
            )
            chunks.append(chunk)

        logger.info(f"Created {len(chunks)} chunks from text ({len(text)} chars)")
        return chunks

    def get_chunk_statistics(self, chunks: List[Chunk]) -> dict:
        """
        Get statistics about chunks.

        Args:
            chunks: List of chunks

        Returns:
            Dict with statistics
        """
        if not chunks:
            return {}

        chunk_sizes = [len(c.content) for c in chunks]

        return {
            "total_chunks": len(chunks),
            "avg_chunk_size": sum(chunk_sizes) / len(chunks),
            "min_chunk_size": min(chunk_sizes),
            "max_chunk_size": max(chunk_sizes),
            "total_characters": sum(chunk_sizes),
        }
