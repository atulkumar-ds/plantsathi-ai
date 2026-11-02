"""Page-aware text chunking for PlantSathi AI.

Strictly preserves page provenance: chunks never cross page boundaries,
ensuring 100% verifiable page citations.
"""

import hashlib
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from src.core.config import settings
from src.ingestion.pdf_loader import ExtractedDocument, PageContent


@dataclass
class DocumentChunk:
    """Represents a chunk of industrial text with complete provenance."""
    chunk_id: str
    document_id: str
    document_name: str
    original_filename: str
    document_type: str
    page_number: int
    chunk_index_in_page: int
    text: str
    char_count: int
    content_hash: str
    equipment_id: str = ""
    department: str = ""
    document_version: str = "1.0"

    def to_metadata(self) -> Dict[str, Any]:
        """Convert chunk attributes to ChromaDB-compatible metadata dictionary."""
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "document_name": self.document_name,
            "original_filename": self.original_filename,
            "document_type": self.document_type,
            "page_number": self.page_number,
            "chunk_index_in_page": self.chunk_index_in_page,
            "char_count": self.char_count,
            "content_hash": self.content_hash,
            "equipment_id": self.equipment_id or "N/A",
            "department": self.department or "N/A",
            "document_version": self.document_version or "1.0",
        }


class Chunker:
    """Paragraph-aware, page-preserving chunker."""

    def __init__(self, chunk_size: Optional[int] = None, chunk_overlap: Optional[int] = None):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

        if self.chunk_overlap >= self.chunk_size:
            raise ValueError(f"Overlap ({self.chunk_overlap}) must be strictly less than chunk size ({self.chunk_size})")

    def chunk_document(
        self,
        extracted_doc: ExtractedDocument,
        document_id: str,
        document_name: Optional[str] = None,
        document_type: str = "Manual",
        equipment_id: str = "",
        department: str = "",
        document_version: str = "1.0"
    ) -> List[DocumentChunk]:
        """Split extracted document pages into page-preserving chunks."""
        doc_name = document_name or extracted_doc.filename
        all_chunks: List[DocumentChunk] = []

        for page in extracted_doc.pages:
            # Skip empty or negligible text pages that will be handled by future OCR
            if not page.text or len(page.text.strip()) < 10:
                continue

            page_chunks = self._chunk_page_text(
                page_text=page.text,
                page_num=page.page_number,
                document_id=document_id,
                document_name=doc_name,
                original_filename=extracted_doc.filename,
                document_type=document_type,
                equipment_id=equipment_id,
                department=department,
                document_version=document_version
            )
            all_chunks.extend(page_chunks)

        return all_chunks

    def _chunk_page_text(
        self,
        page_text: str,
        page_num: int,
        document_id: str,
        document_name: str,
        original_filename: str,
        document_type: str,
        equipment_id: str,
        department: str,
        document_version: str
    ) -> List[DocumentChunk]:
        """Split a single page's text into overlapping chunks honoring paragraph boundaries."""
        paragraphs = [p.strip() for p in page_text.split("\n\n") if p.strip()]
        if not paragraphs:
            paragraphs = [page_text.strip()]

        chunks_text: List[str] = []
        current_chunk_paras: List[str] = []
        current_length = 0

        for para in paragraphs:
            para_len = len(para)

            # If a single paragraph is longer than chunk_size, split by sentences or fixed character window
            if para_len > self.chunk_size:
                # Flush existing buffer
                if current_chunk_paras:
                    chunks_text.append("\n\n".join(current_chunk_paras))
                    current_chunk_paras = []
                    current_length = 0

                # Window-slice long paragraph
                start = 0
                step = self.chunk_size - self.chunk_overlap
                while start < para_len:
                    end = min(start + self.chunk_size, para_len)
                    sub_slice = para[start:end].strip()
                    if sub_slice:
                        chunks_text.append(sub_slice)
                    start += step
                continue

            # Check if adding this paragraph exceeds chunk size
            projected = current_length + para_len + (2 if current_chunk_paras else 0)
            if projected > self.chunk_size:
                if current_chunk_paras:
                    chunks_text.append("\n\n".join(current_chunk_paras))
                    # Overlap: keep the last paragraph if it fits in overlap window
                    last_para = current_chunk_paras[-1]
                    if len(last_para) <= self.chunk_overlap:
                        current_chunk_paras = [last_para, para]
                        current_length = len(last_para) + 2 + para_len
                    else:
                        current_chunk_paras = [para]
                        current_length = para_len
            else:
                current_chunk_paras.append(para)
                current_length = projected

        if current_chunk_paras:
            chunks_text.append("\n\n".join(current_chunk_paras))

        # Convert to DocumentChunk objects
        result: List[DocumentChunk] = []
        for idx, text in enumerate(chunks_text):
            cleaned = text.strip()
            if not cleaned:
                continue

            chunk_id = f"{document_id}_p{page_num:03d}_c{idx:02d}"
            content_hash = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()

            result.append(DocumentChunk(
                chunk_id=chunk_id,
                document_id=document_id,
                document_name=document_name,
                original_filename=original_filename,
                document_type=document_type,
                page_number=page_num,
                chunk_index_in_page=idx,
                text=cleaned,
                char_count=len(cleaned),
                content_hash=content_hash,
                equipment_id=equipment_id,
                department=department,
                document_version=document_version
            ))

        return result
