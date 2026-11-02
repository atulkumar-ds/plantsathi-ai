"""Persistent ChromaDB Vector Store for PlantSathi AI.

Maintains local HNSW index on disk. Operates exclusively with precomputed
local embeddings from BGE-M3 (no remote embedding calls).
"""

from pathlib import Path
from typing import Any, Dict, List, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from src.core.config import settings
from src.ingestion.chunker import DocumentChunk
from src.utils.logging_config import logger


class VectorStore:
    """Local, persistent vector database using ChromaDB."""

    def __init__(self, persist_dir: Optional[Path] = None, collection_name: Optional[str] = None):
        self.persist_dir = persist_dir or settings.CHROMA_DIR
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name or settings.CHROMA_COLLECTION_NAME

        # Initialize ChromaDB with local persistent storage
        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        logger.info(f"Initialized ChromaDB persistent store at {self.persist_dir} (Collection: {self.collection_name})")

    def add_chunks(self, chunks: List[DocumentChunk], embeddings: List[List[float]]) -> int:
        """Insert or upsert precomputed embeddings and metadata into ChromaDB.

        Args:
            chunks: List of DocumentChunk instances.
            embeddings: Corresponding BGE-M3 vector embeddings.

        Returns:
            int: Number of chunks indexed.
        """
        if not chunks:
            return 0

        if len(chunks) != len(embeddings):
            raise ValueError(f"Mismatch: {len(chunks)} chunks vs {len(embeddings)} embeddings.")

        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.text for chunk in chunks]
        metadatas = [chunk.to_metadata() for chunk in chunks]

        # Upsert ensures idempotent indexing (no duplicates if reindexed)
        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )
        logger.info(f"Successfully indexed {len(chunks)} chunks into collection '{self.collection_name}'.")
        return len(chunks)

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search vector database by semantic similarity.

        Returns:
            List[Dict]: List of retrieved results with id, document, metadata, and distance.
        """
        total_count = self.collection.count()
        if total_count == 0:
            return []

        actual_k = min(top_k, total_count)
        query_params: Dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": actual_k,
            "include": ["documents", "metadatas", "distances"]
        }
        if filter_metadata:
            query_params["where"] = filter_metadata

        results = self.collection.query(**query_params)

        formatted_results: List[Dict[str, Any]] = []
        if not results or not results["ids"] or not results["ids"][0]:
            return []

        ids = results["ids"][0]
        docs = results["documents"][0] if results.get("documents") else []
        metas = results["metadatas"][0] if results.get("metadatas") else []
        dists = results["distances"][0] if results.get("distances") else []

        for i in range(len(ids)):
            formatted_results.append({
                "chunk_id": ids[i],
                "text": docs[i] if i < len(docs) else "",
                "metadata": metas[i] if i < len(metas) else {},
                "distance": dists[i] if i < len(dists) else 1.0,
                # Cosine similarity = 1 - cosine distance
                "similarity": round(1.0 - (dists[i] if i < len(dists) else 1.0), 4)
            })

        return formatted_results

    def delete_document(self, document_id: str) -> int:
        """Delete all chunks belonging to a document.

        Returns:
            int: Number of remaining items in collection.
        """
        try:
            self.collection.delete(where={"document_id": document_id})
            remaining = self.collection.count()
            logger.info(f"Deleted chunks for document '{document_id}'. Remaining in collection: {remaining}")
            return remaining
        except Exception as e:
            logger.error(f"Error deleting document '{document_id}' from vector store: {e}")
            raise

    def count(self) -> int:
        """Get total number of chunks currently indexed in vector store."""
        return self.collection.count()

    def list_indexed_document_ids(self) -> List[str]:
        """Fetch unique document_ids indexed in the collection."""
        all_data = self.collection.get(include=["metadatas"])
        if not all_data or not all_data.get("metadatas"):
            return []

        doc_ids = set()
        for meta in all_data["metadatas"]:
            if meta and "document_id" in meta:
                doc_ids.add(meta["document_id"])
        return sorted(list(doc_ids))

    def reset_vector_store(self, confirm: bool = False) -> None:
        """Destructive reset protected by explicit confirmation flag."""
        if not confirm:
            raise ValueError("Destructive reset operation rejected: confirm must be True.")

        logger.warning(f"Resetting vector store collection '{self.collection_name}'...")
        self.client.delete_collection(name=self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        logger.info("Vector store reset complete.")


# Global instance
vector_store = VectorStore()
