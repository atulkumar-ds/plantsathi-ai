"""Tests for page-aware text chunking and provenance preservation."""

from pathlib import Path
import pytest
from src.ingestion.pdf_loader import PDFLoader
from src.ingestion.chunker import Chunker


@pytest.fixture
def extracted_doc():
    pdf_path = Path(__file__).resolve().parent.parent / "examples" / "Pump_P101_Operation_Manual.pdf"
    return PDFLoader.load_pdf(pdf_path, filename="Pump_P101_Operation_Manual.pdf")


def test_chunker_provenance(extracted_doc):
    """Verify that chunks retain precise page provenance and don't mix pages."""
    chunker = Chunker(chunk_size=600, chunk_overlap=100)
    chunks = chunker.chunk_document(
        extracted_doc=extracted_doc,
        document_id="test_doc_001",
        document_name="Pump P-101 Manual",
        document_type="Manual",
        equipment_id="P-101"
    )

    assert len(chunks) >= 5, "Expected at least 1 chunk per page for 5 pages."

    page_numbers_seen = set()
    for chunk in chunks:
        assert chunk.document_id == "test_doc_001"
        assert chunk.equipment_id == "P-101"
        assert chunk.page_number in range(1, 6)
        assert len(chunk.text.strip()) > 0
        assert len(chunk.content_hash) == 64
        assert chunk.chunk_id.startswith("test_doc_001_p")
        page_numbers_seen.add(chunk.page_number)

    # All 5 pages must be represented
    assert page_numbers_seen == {1, 2, 3, 4, 5}


def test_chunk_metadata_conversion(extracted_doc):
    """Verify that chunk metadata dict has all expected keys."""
    chunker = Chunker(chunk_size=800, chunk_overlap=120)
    chunks = chunker.chunk_document(extracted_doc, "doc_test")
    first = chunks[0]
    meta = first.to_metadata()

    required_keys = [
        "chunk_id", "document_id", "document_name", "original_filename",
        "document_type", "page_number", "chunk_index_in_page",
        "char_count", "content_hash", "equipment_id", "department", "document_version"
    ]
    for key in required_keys:
        assert key in meta, f"Missing key '{key}' in metadata"
