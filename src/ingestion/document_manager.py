"""Document Lifecycle and Ingestion Manager for PlantSathi AI.

Coordinates file validation, storage, PDF extraction, page-aware chunking,
embedding generation, vector indexing, and metadata persistence.
"""

import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from src.core.config import settings
from src.database.metadata_store import MetadataStore
from src.embeddings.embedding_service import embedding_service
from src.ingestion.chunker import Chunker, DocumentChunk
from src.ingestion.pdf_loader import PDFLoader, ExtractedDocument
from src.retrieval.vector_store import vector_store
from src.security.privacy import PrivacyGuard, SecurityException
from src.utils.logging_config import logger


@dataclass
class IngestionSummary:
    """Detailed result summary of document ingestion."""
    document_id: str
    document_name: str
    original_filename: str
    file_path: str
    total_pages: int
    pages_with_text: int
    pages_needing_ocr: int
    total_chars: int
    total_chunks: int
    content_hash: str
    status: str
    is_duplicate: bool = False
    message: str = ""


class DocumentManager:
    """Manages document upload, validation, parsing, indexing, and removal."""

    def __init__(self, metadata_db: Optional[MetadataStore] = None):
        self.metadata_store = metadata_db or MetadataStore()
        self.chunker = Chunker()
        self.vector_store = vector_store
        self.embedding_service = embedding_service

    def ingest_pdf(
        self,
        file_source: Union[str, Path, bytes],
        filename: str,
        document_name: Optional[str] = None,
        document_type: str = "Manual",
        equipment_id: str = "",
        department: str = "",
        version: str = "1.0",
        force_reindex: bool = False
    ) -> IngestionSummary:
        """Process and index an industrial PDF document.

        Args:
            file_source: File path or raw bytes.
            filename: Name of the uploaded file.
            document_name: User-defined display name.
            document_type: Category (SOP, Manual, Incident Report, Inspection).
            equipment_id: Associated machinery tag (e.g., P-101).
            department: Factory division (e.g., Maintenance, Operations).
            version: Document revision.
            force_reindex: Whether to reindex if already exists.

        Returns:
            IngestionSummary containing extraction statistics and indexing status.
        """
        clean_filename = PrivacyGuard.sanitize_filename(filename)

        # Read file bytes for hash and validation
        if isinstance(file_source, bytes):
            file_bytes = file_source
        else:
            p = Path(file_source)
            if not p.exists():
                raise FileNotFoundError(f"File not found: {p}")
            with open(p, "rb") as f:
                file_bytes = f.read()

        # Validate file
        is_valid, err_msg = PrivacyGuard.validate_file(clean_filename, file_bytes)
        if not is_valid:
            raise SecurityException(f"File validation failed: {err_msg}")

        # Compute SHA-256 hash
        content_hash = hashlib.sha256(file_bytes).hexdigest()
        document_id = f"doc_{content_hash[:12]}"
        display_name = (document_name or Path(clean_filename).stem).strip()

        # Check duplicate
        existing = self.metadata_store.get_document_by_hash(content_hash)
        if existing and not force_reindex:
            logger.info(f"Duplicate document detected: {clean_filename} matches ID {existing['document_id']}")
            return IngestionSummary(
                document_id=existing["document_id"],
                document_name=existing["document_name"],
                original_filename=existing["original_filename"],
                file_path=existing["file_path"],
                total_pages=existing["total_pages"],
                pages_with_text=existing["pages_with_text"],
                pages_needing_ocr=existing["pages_needing_ocr"],
                total_chars=0,
                total_chunks=existing["total_chunks"],
                content_hash=content_hash,
                status="duplicate",
                is_duplicate=True,
                message=f"Document '{clean_filename}' was already indexed on {existing['created_at']}."
            )
        elif existing and force_reindex:
            try:
                self.vector_store.delete_document(existing["document_id"])
            except Exception as e:
                logger.debug(f"Pre-reindex cleanup note: {e}")

        # Save to local persistent storage
        dest_path = settings.DOCUMENTS_DIR / f"{document_id}_{clean_filename}"
        with open(dest_path, "wb") as f:
            f.write(file_bytes)

        # Extract text page by page
        extracted_doc: ExtractedDocument = PDFLoader.load_pdf(file_source=file_bytes, filename=clean_filename)

        # Chunk document preserving page provenance
        chunks: List[DocumentChunk] = self.chunker.chunk_document(
            extracted_doc=extracted_doc,
            document_id=document_id,
            document_name=display_name,
            document_type=document_type,
            equipment_id=equipment_id,
            department=department,
            document_version=version
        )

        total_chunks = len(chunks)
        if total_chunks == 0:
            logger.warning(f"No extractable text chunks found in '{clean_filename}'. May require OCR.")
            status_text = "ocr_required" if extracted_doc.pages_needing_ocr > 0 else "empty"
        else:
            # Generate local embeddings via BGE-M3
            chunk_texts = [c.text for c in chunks]
            embeddings = self.embedding_service.embed_texts(chunk_texts)

            # Store in ChromaDB
            self.vector_store.add_chunks(chunks=chunks, embeddings=embeddings)
            status_text = "indexed"

        # Register in SQLite metadata store
        doc_record = {
            "document_id": document_id,
            "document_name": display_name,
            "original_filename": clean_filename,
            "file_path": str(dest_path.resolve()),
            "content_hash": content_hash,
            "file_size_bytes": len(file_bytes),
            "total_pages": extracted_doc.total_pages,
            "pages_with_text": extracted_doc.pages_with_text,
            "pages_needing_ocr": extracted_doc.pages_needing_ocr,
            "total_chunks": total_chunks,
            "document_type": document_type,
            "equipment_id": equipment_id,
            "department": department,
            "version": version,
            "status": status_text,
            "error_message": None if status_text == "indexed" else "No extractable text found, OCR module recommended."
        }
        self.metadata_store.register_document(doc_record)

        return IngestionSummary(
            document_id=document_id,
            document_name=display_name,
            original_filename=clean_filename,
            file_path=str(dest_path),
            total_pages=extracted_doc.total_pages,
            pages_with_text=extracted_doc.pages_with_text,
            pages_needing_ocr=extracted_doc.pages_needing_ocr,
            total_chars=extracted_doc.total_chars,
            total_chunks=total_chunks,
            content_hash=content_hash,
            status=status_text,
            is_duplicate=False,
            message=f"Successfully indexed {total_chunks} chunks across {extracted_doc.total_pages} pages."
        )

    def delete_document(self, document_id: str) -> bool:
        """Safely remove a document from vector index, metadata store, and disk."""
        doc = self.metadata_store.get_document_by_id(document_id)
        if not doc:
            logger.warning(f"Document {document_id} not found in metadata store.")
            return False

        # 1. Delete from vector store
        try:
            self.vector_store.delete_document(document_id)
        except Exception as e:
            logger.warning(f"Vector store deletion warning for {document_id}: {e}")

        # 2. Delete physical file if present
        try:
            file_path = Path(doc["file_path"])
            if file_path.exists():
                file_path.unlink()
                logger.info(f"Removed physical file: {file_path}")
        except Exception as e:
            logger.warning(f"File deletion warning for {document_id}: {e}")

        # 3. Delete from metadata store
        success = self.metadata_store.delete_document(document_id)
        logger.info(f"Deleted document {document_id} from metadata store: {success}")
        return success

    def list_documents(self) -> List[Dict[str, Any]]:
        """List all registered documents."""
        return self.metadata_store.list_documents()

    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get details for a single document."""
        return self.metadata_store.get_document_by_id(document_id)


# Global instance
document_manager = DocumentManager()
