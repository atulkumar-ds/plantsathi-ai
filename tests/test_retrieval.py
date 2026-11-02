"""Tests for document manager, vector store, and semantic retrieval."""

from pathlib import Path
import pytest
from src.ingestion.document_manager import document_manager
from src.retrieval.retriever import retriever
from src.retrieval.vector_store import vector_store


@pytest.fixture(scope="module")
def indexed_demo_doc():
    pdf_path = Path(__file__).resolve().parent.parent / "examples" / "Pump_P101_Operation_Manual.pdf"
    summary = document_manager.ingest_pdf(
        file_source=pdf_path,
        filename="Pump_P101_Operation_Manual.pdf",
        document_name="Pump P-101 Technical Manual",
        document_type="Manual",
        equipment_id="P-101",
        department="Mineral Processing",
        version="1.0",
        force_reindex=True
    )
    return summary


def test_document_ingestion_and_duplicate(indexed_demo_doc):
    """Verify document ingestion and duplicate detection."""
    assert indexed_demo_doc.status == "indexed"
    assert indexed_demo_doc.total_pages == 5
    assert indexed_demo_doc.total_chunks > 0

    # Ingest again without force_reindex -> should report duplicate
    pdf_path = Path(__file__).resolve().parent.parent / "examples" / "Pump_P101_Operation_Manual.pdf"
    dup_summary = document_manager.ingest_pdf(
        file_source=pdf_path,
        filename="Pump_P101_Operation_Manual.pdf"
    )
    assert dup_summary.is_duplicate is True
    assert dup_summary.document_id == indexed_demo_doc.document_id


def test_semantic_retrieval_lubrication(indexed_demo_doc):
    """Verify semantic retrieval finds the lubrication section on Page 3."""
    passages = retriever.retrieve("What type of lubricant oil should be used in the pump bearing?", top_k=3)
    assert len(passages) > 0

    top_hit = passages[0]
    # Page 3 contains ISO VG 68 synthetic oil
    assert "ISO VG 68" in top_hit.text or any("ISO VG 68" in p.text for p in passages)
    pages = [p.page_number for p in passages]
    assert 3 in pages


def test_semantic_retrieval_troubleshooting(indexed_demo_doc):
    """Verify semantic retrieval finds Fault Code E-101 on Page 4."""
    passages = retriever.retrieve("How do I fix excessive bearing temperature fault code E-101?", top_k=3)
    assert len(passages) > 0
    assert any("E-101" in p.text for p in passages)
    pages = [p.page_number for p in passages]
    assert 4 in pages


def test_vector_store_persistence():
    """Verify vector store count is greater than zero and indexed documents list."""
    assert vector_store.count() > 0
    doc_ids = vector_store.list_indexed_document_ids()
    assert len(doc_ids) > 0
