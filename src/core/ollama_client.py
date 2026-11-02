"""Ollama Client Interface for PlantSathi AI.

Provides robust, privacy-hardened communication with the local Ollama instance:
- Strictly enforces local-only HTTP communication.
- Embedding generation using bge-m3.
- Answer generation using qwen3:4b-instruct.
- Explicit error handling for timeouts, offline daemon, or missing models.
- Never downloads remote models or uses cloud fallback.
"""

from typing import Any, Dict, List, Optional, Union
import requests
from src.core.config import settings
from src.security.privacy import PrivacyGuard, SecurityException
from src.utils.logging_config import logger


class OllamaClientError(Exception):
    """Base exception for Ollama client errors."""
    pass


class OllamaConnectionError(OllamaClientError):
    """Raised when the local Ollama instance cannot be reached."""
    pass


class OllamaModelNotFoundError(OllamaClientError):
    """Raised when a required local model is not installed."""
    pass


class OllamaInferenceError(OllamaClientError):
    """Raised when inference fails or times out."""
    pass


class OllamaClient:
    """Local-only Ollama API client."""

    def __init__(self, base_url: Optional[str] = None, timeout: Optional[int] = None):
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.timeout = timeout or settings.OLLAMA_TIMEOUT_SECONDS

        # Verify privacy boundary
        PrivacyGuard.validate_local_endpoint(self.base_url)

    def check_ollama_connection(self) -> bool:
        """Check whether local Ollama daemon is active and responsive."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return resp.status_code == 200
        except Exception as e:
            logger.debug(f"Ollama connection check failed: {e}")
            return False

    def get_installed_models(self) -> List[str]:
        """Fetch list of locally installed model tags."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if resp.status_code != 200:
                raise OllamaConnectionError(f"Ollama returned HTTP {resp.status_code}: {resp.text}")
            data = resp.json()
            models = [m.get("name", "") for m in data.get("models", [])]
            return models
        except requests.exceptions.ConnectionError as e:
            raise OllamaConnectionError(
                f"Cannot connect to local Ollama at {self.base_url}. "
                "Ensure Ollama is running locally ('ollama serve')."
            ) from e
        except Exception as e:
            raise OllamaClientError(f"Error fetching installed models: {e}") from e

    def check_required_models(self, required_models: Optional[List[str]] = None) -> Dict[str, bool]:
        """Verify whether required models are present in local Ollama repository."""
        if required_models is None:
            required_models = [settings.LLM_MODEL, settings.EMBEDDING_MODEL]

        installed = self.get_installed_models()
        status: Dict[str, bool] = {}

        for req in required_models:
            # Match either exact tag ('qwen3:4b-instruct') or base name ('bge-m3' vs 'bge-m3:latest')
            req_base = req.split(":")[0]
            matched = any(
                req == inst or (req_base == inst.split(":")[0] and (":latest" in inst or ":" not in req))
                for inst in installed
            )
            status[req] = matched

        return status

    def generate_embeddings(self, input_texts: Union[str, List[str]], model: Optional[str] = None) -> List[List[float]]:
        """Generate vector embeddings locally via Ollama using BGE-M3.

        Returns:
            List[List[float]]: List of 1024-dimensional float vectors.
        """
        model_name = model or settings.EMBEDDING_MODEL
        if isinstance(input_texts, str):
            input_texts = [input_texts]

        if not input_texts:
            return []

        endpoint = f"{self.base_url}/api/embed"
        payload = {
            "model": model_name,
            "input": input_texts
        }

        try:
            resp = requests.post(endpoint, json=payload, timeout=self.timeout)
            if resp.status_code == 404:
                # Fallback to legacy /api/embeddings for older Ollama versions if needed
                return self._generate_embeddings_legacy(input_texts, model_name)
            if resp.status_code != 200:
                raise OllamaInferenceError(f"Embedding request failed with HTTP {resp.status_code}: {resp.text}")

            result = resp.json()
            embeddings = result.get("embeddings", [])
            if not embeddings:
                raise OllamaInferenceError("Ollama returned empty embeddings array.")

            return embeddings

        except requests.exceptions.ConnectionError as e:
            raise OllamaConnectionError(f"Cannot reach local Ollama for embeddings at {self.base_url}") from e
        except requests.exceptions.Timeout as e:
            raise OllamaInferenceError(f"Embedding generation timed out after {self.timeout}s.") from e
        except Exception as e:
            if isinstance(e, OllamaClientError):
                raise
            raise OllamaInferenceError(f"Embedding generation error: {e}") from e

    def _generate_embeddings_legacy(self, input_texts: List[str], model: str) -> List[List[float]]:
        """Fallback for single-text embedding generation via /api/embeddings."""
        endpoint = f"{self.base_url}/api/embeddings"
        embeddings: List[List[float]] = []

        for text in input_texts:
            payload = {"model": model, "prompt": text}
            resp = requests.post(endpoint, json=payload, timeout=self.timeout)
            if resp.status_code != 200:
                raise OllamaInferenceError(f"Legacy embedding request failed: {resp.text}")
            emb = resp.json().get("embedding", [])
            embeddings.append(emb)

        return embeddings

    def generate_answer(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None
    ) -> str:
        """Generate response text locally using Qwen3."""
        model_name = model or settings.LLM_MODEL
        temp = temperature if temperature is not None else settings.GENERATION_TEMPERATURE

        endpoint = f"{self.base_url}/api/generate"
        payload: Dict[str, Any] = {
            "model": model_name,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temp,
            }
        }
        if system_prompt:
            payload["system"] = system_prompt

        try:
            resp = requests.post(endpoint, json=payload, timeout=self.timeout)
            if resp.status_code != 200:
                raise OllamaInferenceError(f"LLM generation failed with HTTP {resp.status_code}: {resp.text}")

            data = resp.json()
            return data.get("response", "").strip()

        except requests.exceptions.ConnectionError as e:
            raise OllamaConnectionError(f"Cannot reach local Ollama for LLM generation at {self.base_url}") from e
        except requests.exceptions.Timeout as e:
            raise OllamaInferenceError(f"LLM answer generation timed out after {self.timeout}s.") from e
        except Exception as e:
            if isinstance(e, OllamaClientError):
                raise
            raise OllamaInferenceError(f"LLM answer generation error: {e}") from e


# Singleton instance
ollama_client = OllamaClient()
