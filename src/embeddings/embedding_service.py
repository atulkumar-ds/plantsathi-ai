"""Embedding Service for PlantSathi AI.

Generates dense multilingual embeddings using local BGE-M3 through Ollama.
Includes batching, vector dimension verification, and privacy enforcement.
"""

from typing import List, Optional
from src.core.config import settings
from src.core.ollama_client import ollama_client, OllamaClientError
from src.utils.logging_config import logger


class EmbeddingService:
    """Manages local embedding creation with validation and batching."""

    EXPECTED_DIMENSION = 1024

    def __init__(self, model_name: Optional[str] = None, batch_size: int = 16):
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self.batch_size = batch_size
        self.client = ollama_client

    def embed_text(self, text: str) -> List[float]:
        """Generate embedding for a single text string."""
        if not text or not text.strip():
            raise ValueError("Cannot generate embedding for empty text.")

        results = self.client.generate_embeddings([text], model=self.model_name)
        if not results:
            raise OllamaClientError("No embedding vector returned.")

        vec = results[0]
        self._verify_dimension(vec)
        return vec

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts in manageable local batches."""
        if not texts:
            return []

        all_embeddings: List[List[float]] = []

        # Process in batches to respect 4 GB VRAM constraints
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i : i + self.batch_size]
            try:
                batch_embeddings = self.client.generate_embeddings(batch, model=self.model_name)
            except Exception as e:
                # If batch request fails, fall back to individual requests in this batch
                logger.warning(f"Batch embedding failed ({e}), falling back to item-by-item generation.")
                batch_embeddings = []
                for item in batch:
                    batch_embeddings.append(self.embed_text(item))

            for vec in batch_embeddings:
                self._verify_dimension(vec)
                all_embeddings.append(vec)

        return all_embeddings

    def _verify_dimension(self, vector: List[float]) -> None:
        """Verify vector dimension matches BGE-M3 (1024)."""
        if len(vector) != self.EXPECTED_DIMENSION:
            raise ValueError(
                f"Vector dimension mismatch! Expected {self.EXPECTED_DIMENSION}, "
                f"got {len(vector)}. Ensure BGE-M3 is the active embedding model."
            )


# Global instance
embedding_service = EmbeddingService()
