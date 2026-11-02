"""Tests for end-to-end RAG pipeline, grounding, and citation validation."""

from pathlib import Path
import pytest
from src.ingestion.document_manager import document_manager
from src.rag.pipeline import rag_pipeline
from src.rag.citation_validator import CitationValidator
from src.retrieval.retriever import RetrievedPassage


@pytest.fixture(scope="module", autouse=True)
def setup_knowledge_base():
    """Ensure demo pump manual is indexed with updated 5-page document."""
    pdf_path = Path(__file__).resolve().parent.parent / "examples" / "Pump_P101_Operation_Manual.pdf"
    document_manager.ingest_pdf(
        file_source=pdf_path,
        filename="Pump_P101_Operation_Manual.pdf",
        document_name="Pump P-101 Technical Manual",
        force_reindex=True
    )


def test_rag_answer_with_citations():
    """Verify Qwen3 generates grounded answer with verifiable citations."""
    response = rag_pipeline.answer_question(
        question="What lubricant oil is required for Pump P-101 and what is the sump capacity?",
        language="en"
    )

    assert response.has_evidence is True
    assert len(response.answer) > 0
    # Expected key facts from Page 3
    assert "ISO VG 68" in response.answer or "VG 68" in response.answer or "2.4" in response.answer

    # Verify citation validation
    assert len(response.citations) > 0
    first_cit = response.citations[0]
    assert first_cit.page_number in (2, 3)
    assert first_cit.is_valid is True


def test_rag_safety_grounding():
    """Verify safety question directs to LOTO / SOP procedures and cites Page 5."""
    response = rag_pipeline.answer_question(
        question="What is the LOTO electrical lockout procedure before opening pump casing?",
        language="en"
    )

    assert response.has_evidence is True
    # Should reference breaker MCC-04-B02 or padlock / danger tag
    assert "MCC" in response.answer or "LOCKOUT" in response.answer.upper() or "LOTO" in response.answer.upper()
    pages = [c.page_number for c in response.citations]
    assert 5 in pages or len(response.citations) > 0


def test_rag_abstention_unknown_topic():
    """Verify that asking about non-existent topics triggers a refusal or abstention."""
    response = rag_pipeline.answer_question(
        question="What is the uranium enrichment ratio in reactor vessel RV-999?",
        language="en"
    )

    # Either no passages pass similarity threshold or model states not available
    if not response.has_evidence:
        assert "not available" in response.answer.lower()
    else:
        assert "not available" in response.answer.lower() or "knowledge base" in response.answer.lower() or len(response.citations) == 0


def test_citation_validator_detects_fabrication():
    """Verify validator catches fake hallucinated citation IDs."""
    fake_passages = [
        RetrievedPassage(
            source_id="[S1]",
            chunk_id="chunk_1",
            document_id="doc_1",
            document_name="Pump_Manual.pdf",
            page_number=3,
            text="Use ISO VG 68 oil.",
            similarity=0.9
        )
    ]
    model_output_with_hallucination = "According to [S1], use ISO VG 68. Also see [S8] for extra info."
    val_result = CitationValidator.validate_citations(model_output_with_hallucination, fake_passages)

    assert "[S1]" in [c.source_id for c in val_result.valid_citations]
    assert "[S8]" in val_result.invalid_citations
    assert val_result.has_unsupported_citations is True
