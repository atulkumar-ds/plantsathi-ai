"""PDF extraction module using PyMuPDF for PlantSathi AI.

Extracts text page-by-page, preserving provenance and detecting scanned/low-text pages.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
import pymupdf  # PyMuPDF
from src.ingestion.text_cleaner import TextCleaner
from src.utils.logging_config import logger


class PDFProcessingError(Exception):
    """Raised when PDF extraction fails or file is corrupted."""
    pass


class PDFPasswordProtectedError(PDFProcessingError):
    """Raised when PDF is encrypted and requires a password."""
    pass


@dataclass
class PageContent:
    """Represents extracted text and metadata for a single PDF page."""
    page_number: int  # 1-indexed
    text: str
    char_count: int
    needs_ocr: bool
    images_count: int = 0


@dataclass
class ExtractedDocument:
    """Represents a fully extracted PDF document."""
    file_path: str
    filename: str
    total_pages: int
    pages_with_text: int
    pages_needing_ocr: int
    total_chars: int
    metadata: Dict[str, Any]
    pages: List[PageContent] = field(default_factory=list)


class PDFLoader:
    """Safe, page-preserving PDF extraction engine."""

    MIN_TEXT_CHARS_FOR_OCR_THRESHOLD = 50

    @classmethod
    def load_pdf(cls, file_source: Union[str, Path, bytes], filename: str = "document.pdf") -> ExtractedDocument:
        """Load and extract text page-by-page from a file path or in-memory bytes.

        Args:
            file_source: Path to PDF or raw bytes.
            filename: Original filename for logging/provenance.

        Returns:
            ExtractedDocument containing page-level contents and statistics.
        """
        try:
            if isinstance(file_source, bytes):
                doc = pymupdf.open(stream=file_source, filetype="pdf")
                file_path_str = f"in-memory://{filename}"
            else:
                p = Path(file_source)
                if not p.exists():
                    raise PDFProcessingError(f"File not found: {p}")
                doc = pymupdf.open(str(p))
                file_path_str = str(p.resolve())

        except Exception as e:
            raise PDFProcessingError(f"Failed to open PDF '{filename}': {e}") from e

        if doc.needs_pass:
            doc.close()
            raise PDFPasswordProtectedError(f"PDF '{filename}' is encrypted or password-protected.")

        total_pages = len(doc)
        if total_pages == 0:
            doc.close()
            raise PDFProcessingError(f"PDF '{filename}' contains 0 pages.")

        raw_meta = doc.metadata or {}
        doc_metadata = {
            "title": raw_meta.get("title", ""),
            "author": raw_meta.get("author", ""),
            "subject": raw_meta.get("subject", ""),
            "creator": raw_meta.get("creator", ""),
            "creation_date": raw_meta.get("creationDate", ""),
            "total_pages": total_pages,
        }

        pages: List[PageContent] = []
        pages_with_text = 0
        pages_needing_ocr = 0
        total_chars = 0

        for page_idx in range(total_pages):
            page_num = page_idx + 1
            page = doc[page_idx]

            raw_text = page.get_text("text") or ""
            cleaned_text = TextCleaner.clean_text(raw_text)
            char_len = len(cleaned_text)
            image_list = page.get_images() or []

            # Detect if page likely requires OCR (scanned diagram, image-only page)
            needs_ocr = char_len < cls.MIN_TEXT_CHARS_FOR_OCR_THRESHOLD

            if needs_ocr:
                pages_needing_ocr += 1
            else:
                pages_with_text += 1

            total_chars += char_len
            pages.append(PageContent(
                page_number=page_num,
                text=cleaned_text,
                char_count=char_len,
                needs_ocr=needs_ocr,
                images_count=len(image_list)
            ))

        doc.close()

        logger.info(
            f"Extracted PDF '{filename}': {total_pages} pages, {pages_with_text} with text, "
            f"{pages_needing_ocr} need OCR, {total_chars} total characters."
        )

        return ExtractedDocument(
            file_path=file_path_str,
            filename=filename,
            total_pages=total_pages,
            pages_with_text=pages_with_text,
            pages_needing_ocr=pages_needing_ocr,
            total_chars=total_chars,
            metadata=doc_metadata,
            pages=pages
        )
