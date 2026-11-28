"""Semantic Document Retriever for PlantSathi AI.

Translates queries into local BGE-M3 embeddings and retrieves the top-K
grounded passages from persistent ChromaDB with similarity filtering.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from src.core.config import settings
from src.embeddings.embedding_service import embedding_service
from src.retrieval.vector_store import vector_store
from src.security.privacy import PrivacyGuard
from src.utils.logging_config import logger


@dataclass
class RetrievedPassage:
    """Represents a retrieved passage formatted for context construction and citation."""
    source_id: str  # e.g., '[S1]'
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    text: str
    similarity: float
    equipment_id: str = ""
    department: str = ""
    version: str = "1.0"

    def format_citation(self) -> str:
        """Formatted human-readable citation label."""
        return f"[{self.document_name}, Page {self.page_number}]"


class Retriever:
    """Retrieves ranked relevant passages from local vector store."""

    def __init__(self, top_k: Optional[int] = None, min_similarity: float = 0.20):
        self.top_k = top_k or settings.TOP_K_RETRIEVAL
        self.min_similarity = min_similarity
        self.embedding_service = embedding_service
        self.vector_store = vector_store

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[RetrievedPassage]:
        """Retrieve top passages for a user question.

        Args:
            query: User's industrial query.
            top_k: Optional override for number of passages.
            filter_metadata: Optional metadata filter dictionary (e.g., equipment_id).

        Returns:
            List[RetrievedPassage]: Ordered list of relevant context passages.
        """
        cleaned_query = query.strip()
        if not cleaned_query:
            return []

        k = top_k or self.top_k

        # Check if vector store has any documents
        if self.vector_store.count() == 0:
            logger.info("Vector store is empty. No passages to retrieve.")
            return []

        # 1. Generate query embedding locally via BGE-M3
        query_embedding = self.embedding_service.embed_text(cleaned_query)

        # 2. Search persistent ChromaDB
        raw_results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=k,
            filter_metadata=filter_metadata
        )

        # 3. Dynamic relevance cutoff to prevent cross-document topic contamination
        max_sim = max((res.get("similarity", 0.0) for res in raw_results), default=0.0)
        dynamic_floor = max(self.min_similarity, max_sim - 0.18) if max_sim >= 0.45 else self.min_similarity

        passages: List[RetrievedPassage] = []
        source_idx = 1

        for res in raw_results:
            sim = res.get("similarity", 0.0)
            if sim < dynamic_floor:
                logger.debug(f"Discarding passage {res['chunk_id']} below dynamic floor {dynamic_floor:.3f} (sim: {sim:.3f})")
                continue

            meta = res.get("metadata", {})
            safe_text = PrivacyGuard.sanitize_context_block(res.get("text", ""))

            passages.append(RetrievedPassage(
                source_id=f"[S{source_idx}]",
                chunk_id=res["chunk_id"],
                document_id=meta.get("document_id", "Unknown"),
                document_name=meta.get("document_name", "Unknown Document"),
                page_number=meta.get("page_number", 1),
                text=safe_text,
                similarity=sim,
                equipment_id=meta.get("equipment_id", ""),
                department=meta.get("department", ""),
                version=meta.get("document_version", "1.0")
            ))
            source_idx += 1

        logger.info(f"Retrieved {len(passages)} passages for query: '{cleaned_query[:60]}...'")
        return passages


# Global instance
retriever = Retriever()
