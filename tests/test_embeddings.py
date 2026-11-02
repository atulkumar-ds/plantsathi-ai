"""Tests for local embedding service and dimension integrity."""

import pytest
from src.embeddings.embedding_service import embedding_service


def test_single_embedding_dimension():
    """Verify single text embedding produces exactly 1024 dimensions."""
    vec = embedding_service.embed_text("Slurry pump casing liner replacement checklist")
    assert isinstance(vec, list)
    assert len(vec) == 1024
    assert all(isinstance(x, float) for x in vec[:10])


def test_batch_embeddings():
    """Verify batch embedding generation handles multiple passages with consistent shapes."""
    texts = [
        "Bearing lubrication schedule with ISO VG 68 oil",
        "Suction valve isolation procedure",
        "High vibration fault code E-102 diagnosis"
    ]
    vectors = embedding_service.embed_texts(texts)
    assert len(vectors) == 3
    for v in vectors:
        assert len(v) == 1024


def test_empty_text_rejection():
    """Verify empty text raises ValueError."""
    with pytest.raises(ValueError):
        embedding_service.embed_text("   ")
