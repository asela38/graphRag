"""
Vector Embedding Value Object

Represents a vector embedding for semantic search.
Wraps the raw vector with metadata and utility methods.
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import math


@dataclass(frozen=True)
class VectorEmbedding:
    """
    Immutable vector embedding for semantic search.

    Embeddings are dense vector representations of text that capture
    semantic meaning. Similar concepts have similar vectors (by cosine
    similarity).

    This value object wraps the raw embedding vector with metadata
    about the model used and provides utility methods.

    Attributes:
        vector: The embedding vector (list of floats)
        model: Model used to generate embedding (e.g., "text-embedding-3-small")
        dimensions: Number of dimensions (e.g., 1536 for OpenAI)
        metadata: Additional metadata
    """

    vector: List[float]
    model: str
    dimensions: int
    metadata: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        """Validate embedding on creation"""
        if not self.vector or len(self.vector) == 0:
            raise ValueError("Embedding vector cannot be empty")

        if len(self.vector) != self.dimensions:
            raise ValueError(
                f"Vector length ({len(self.vector)}) does not match "
                f"specified dimensions ({self.dimensions})"
            )

        # Validate all values are floats
        if not all(isinstance(v, (int, float)) for v in self.vector):
            raise ValueError("All vector values must be numeric")

    @classmethod
    def create(
        cls,
        vector: List[float],
        model: str = "text-embedding-3-small",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> "VectorEmbedding":
        """
        Factory method to create embedding with auto-detected dimensions.

        Args:
            vector: Embedding vector
            model: Model name
            metadata: Optional metadata

        Returns:
            New VectorEmbedding instance
        """
        return cls(
            vector=vector,
            model=model,
            dimensions=len(vector),
            metadata=metadata,
        )

    def magnitude(self) -> float:
        """
        Calculate vector magnitude (L2 norm).

        Returns:
            Magnitude of the vector
        """
        return math.sqrt(sum(v * v for v in self.vector))

    def normalize(self) -> "VectorEmbedding":
        """
        Create a normalized version of this embedding.

        Normalized vectors have magnitude 1.0, useful for cosine similarity.

        Returns:
            New normalized VectorEmbedding
        """
        mag = self.magnitude()
        if mag == 0:
            raise ValueError("Cannot normalize zero vector")

        normalized_vector = [v / mag for v in self.vector]

        return VectorEmbedding(
            vector=normalized_vector,
            model=self.model,
            dimensions=self.dimensions,
            metadata=self.metadata,
        )

    def cosine_similarity(self, other: "VectorEmbedding") -> float:
        """
        Calculate cosine similarity with another embedding.

        Cosine similarity ranges from -1 (opposite) to 1 (identical).
        For normalized vectors, this is just the dot product.

        Args:
            other: Another VectorEmbedding

        Returns:
            Cosine similarity score

        Raises:
            ValueError: If dimensions don't match
        """
        if self.dimensions != other.dimensions:
            raise ValueError(
                f"Cannot compare embeddings with different dimensions: "
                f"{self.dimensions} vs {other.dimensions}"
            )

        # Dot product
        dot_product = sum(a * b for a, b in zip(self.vector, other.vector))

        # Magnitudes
        mag_a = self.magnitude()
        mag_b = other.magnitude()

        if mag_a == 0 or mag_b == 0:
            return 0.0

        return dot_product / (mag_a * mag_b)

    def is_similar_to(self, other: "VectorEmbedding", threshold: float = 0.8) -> bool:
        """
        Check if this embedding is similar to another.

        Args:
            other: Another VectorEmbedding
            threshold: Similarity threshold (default 0.8)

        Returns:
            True if cosine similarity >= threshold
        """
        return self.cosine_similarity(other) >= threshold

    def to_list(self) -> List[float]:
        """
        Get raw vector as list.

        Returns:
            List of float values
        """
        return list(self.vector)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "vector": self.vector,
            "model": self.model,
            "dimensions": self.dimensions,
            "metadata": self.metadata or {},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VectorEmbedding":
        """Create VectorEmbedding from dictionary"""
        return cls(
            vector=data["vector"],
            model=data["model"],
            dimensions=data["dimensions"],
            metadata=data.get("metadata"),
        )

    @classmethod
    def zero_vector(cls, dimensions: int = 1536, model: str = "text-embedding-3-small") -> "VectorEmbedding":
        """
        Create a zero vector (all zeros).

        Useful for testing or as a placeholder.

        Args:
            dimensions: Number of dimensions
            model: Model name

        Returns:
            Zero VectorEmbedding
        """
        return cls(
            vector=[0.0] * dimensions,
            model=model,
            dimensions=dimensions,
        )

    def __repr__(self) -> str:
        """String representation"""
        return (
            f"VectorEmbedding("
            f"model={self.model}, "
            f"dimensions={self.dimensions}, "
            f"magnitude={self.magnitude():.4f})"
        )
