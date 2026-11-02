"""Model Manager for PlantSathi AI.

Orchestrates local model verification, hardware readiness (4 GB VRAM limit awareness),
health reporting, and runtime model selection.
"""

from typing import Any, Dict, List
from src.core.config import settings
from src.core.ollama_client import ollama_client, OllamaClientError
from src.utils.logging_config import logger


class ModelManager:
    """Manages model availability, checks, and hardware awareness."""

    def __init__(self):
        self.client = ollama_client

    def get_system_health(self) -> Dict[str, Any]:
        """Produce comprehensive health report for System Status and Dashboard views."""
        is_connected = self.client.check_ollama_connection()
        installed_models: List[str] = []
        required_status = {
            settings.LLM_MODEL: False,
            settings.EMBEDDING_MODEL: False
        }

        if is_connected:
            try:
                installed_models = self.client.get_installed_models()
                required_status = self.client.check_required_models([
                    settings.LLM_MODEL,
                    settings.EMBEDDING_MODEL
                ])
            except OllamaClientError as e:
                logger.error(f"Error querying model status: {e}")

        all_ready = is_connected and all(required_status.values())

        return {
            "ollama_connected": is_connected,
            "ollama_base_url": settings.OLLAMA_BASE_URL,
            "llm_model": settings.LLM_MODEL,
            "llm_available": required_status.get(settings.LLM_MODEL, False),
            "embedding_model": settings.EMBEDDING_MODEL,
            "embedding_available": required_status.get(settings.EMBEDDING_MODEL, False),
            "all_models_ready": all_ready,
            "installed_models": installed_models,
            "local_only_mode": settings.LOCAL_ONLY_ENFORCED
        }

    def test_llm_inference(self, prompt: str = "Industrial check: respond with 'OK'") -> str:
        """Run a test prompt through Qwen3."""
        return self.client.generate_answer(
            prompt=prompt,
            system_prompt="You are an industrial verification agent. Keep answers minimal."
        )

    def test_embedding_inference(self, text: str = "Test embedding generation") -> int:
        """Test BGE-M3 embedding generation and return vector dimension."""
        embeddings = self.client.generate_embeddings(text)
        if not embeddings or not embeddings[0]:
            raise OllamaClientError("Failed to obtain embedding vector.")
        return len(embeddings[0])


# Global instance
model_manager = ModelManager()
