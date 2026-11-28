"""Regression and correctness tests for PlantSathi AI.

Validates:
1. Cross-document retrieval isolation (DSA vs. Pump P-101).
2. Document scoping and metadata filtering.
3. Citation validation and hallucination sanitization.
4. Offline TTS WAV audio generation (Windows SAPI5).
5. Offline STT status reporting.
6. Multilingual retrieval alignment (English, Hindi, Telugu).
"""

from pathlib import Path
import pytest
from src.retrieval.retriever import retriever, RetrievedPassage
from src.rag.citation_validator import CitationValidator
from src.rag.pipeline import rag_pipeline
from src.voice.text_to_speech import local_tts
from src.voice.speech_to_text import local_stt
from src.voice.voice_copilot import voice_copilot


def test_cross_document_isolation():
    """Verify that DSA queries retrieve DSA chunks and Pump queries retrieve Pump chunks."""
    # DSA Query: should retrieve Dsa document passages only
    dsa_passages = retriever.retrieve("binary search tree insertion time complexity", top_k=3)
    assert len(dsa_passages) > 0
    for p in dsa_passages:
        assert "dsa" in p.document_name.lower() or "dsa" in p.chunk_id.lower()
        assert "pump" not in p.document_name.lower()

    # Pump Query: should retrieve Pump P-101 manual passages only
    pump_passages = retriever.retrieve("ISO VG 68 lubricant oil bearing sump capacity", top_k=3)
    assert len(pump_passages) > 0
    for p in pump_passages:
        assert "pump" in p.document_name.lower() or "p101" in p.chunk_id.lower()
        assert "dsa" not in p.document_name.lower()


def test_scoped_document_filtering():
    """Verify that filter_metadata restricts retrieval to the selected document."""
    # Explicitly filter for Pump manual
    passages = retriever.retrieve(
        "time complexity",
        top_k=3,
        filter_metadata={"document_name": "Pump P-101 Technical Manual"}
    )
    # Even if query mentions "time complexity", all returned results MUST be from Pump manual
    for p in passages:
        assert p.document_name == "Pump P-101 Technical Manual"


def test_citation_sanitization():
    """Verify that fabricated citations are converted to [UNVERIFIED CITATION: S#]."""
    mock_passages = [
        RetrievedPassage(
            source_id="[S1]",
            chunk_id="chunk_1",
            document_id="doc_1",
            document_name="Pump P-101 Technical Manual",
            page_number=3,
            text="ISO VG 68 oil is recommended.",
            similarity=0.92
        )
    ]
    raw_text = "Use ISO VG 68 oil [S1]. For motor details, inspect the stator [S9]."
    val = CitationValidator.validate_citations(raw_text, mock_passages)
    
    assert "[S1]" in [c.source_id for c in val.valid_citations]
    assert "[S9]" in val.invalid_citations
    
    sanitized = CitationValidator.sanitize_answer_citations(raw_text, val)
    assert "[S1]" in sanitized
    assert "[UNVERIFIED CITATION: S9]" in sanitized
    assert "[S9]" not in sanitized


def test_local_offline_tts():
    """Verify Windows SAPI5 synthesizes a valid PCM WAV file locally."""
    wav_path = local_tts.synthesize_to_wav("PlantSathi AI offline voice regression test operational.")
    assert wav_path is not None
    assert wav_path.exists()
    assert wav_path.stat().st_size > 1000
    with open(wav_path, "rb") as f:
        header = f.read(4)
        assert header == b"RIFF"


def test_local_stt_engine_info():
    """Verify STT engine exposes privacy guarantee and status."""
    info = local_stt.get_engine_info()
    assert info["offline_only"] is True
    assert "en" in info["supported_languages"]
    assert "hi" in info["supported_languages"]
    assert "te" in info["supported_languages"]


def test_multilingual_semantic_alignment():
    """Verify BGE-M3 cross-lingual retrieval maps Hindi and Telugu queries to the lubrication manual."""
    # Hindi query
    hi_passages = retriever.retrieve("पंप P-101 के लिए कौन सा ल्यूब्रिकेंट ऑयल आवश्यक है?", top_k=2)
    assert len(hi_passages) > 0
    assert any(p.page_number == 3 for p in hi_passages)

    # Telugu query
    te_passages = retriever.retrieve("పంప్ P-101 కోసం ఏ లూబ్రికెంట్ ఆయిల్ అవసరం?", top_k=2)
    assert len(te_passages) > 0
    assert any(p.page_number == 3 for p in te_passages)
