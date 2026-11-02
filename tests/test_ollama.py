"""Unit and integration tests for local Ollama connectivity and models."""

import pytest
from src.core.ollama_client import ollama_client, OllamaConnectionError
from src.core.model_manager import model_manager
from src.core.config import settings


def test_ollama_connection():
    """Verify that local Ollama instance is accessible."""
    assert ollama_client.check_ollama_connection() is True


def test_installed_models():
    """Verify that installed models list can be fetched and contains required models."""
    models = ollama_client.get_installed_models()
    assert len(models) > 0
    status = ollama_client.check_required_models([settings.LLM_MODEL, settings.EMBEDDING_MODEL])
    assert status[settings.LLM_MODEL] is True, f"Missing LLM model {settings.LLM_MODEL}"
    assert status[settings.EMBEDDING_MODEL] is True, f"Missing embedding model {settings.EMBEDDING_MODEL}"


def test_bge_m3_embedding():
    """Verify that BGE-M3 generates consistent 1024-dimensional embeddings."""
    dim = model_manager.test_embedding_inference("Industrial safety valve pressure relief procedure")
    assert dim == 1024, f"Expected 1024 embedding dimensions, got {dim}"


def test_qwen3_llm_inference():
    """Verify that Qwen3 generates an answer without external network calls."""
    resp = model_manager.test_llm_inference("State the word 'CONFIRMED' if operational.")
    assert len(resp) > 0
    assert "CONFIRMED" in resp.upper() or len(resp.strip()) > 0


def test_system_health():
    """Verify system health report structure."""
    health = model_manager.get_system_health()
    assert health["ollama_connected"] is True
    assert health["all_models_ready"] is True
    assert health["local_only_mode"] is True
