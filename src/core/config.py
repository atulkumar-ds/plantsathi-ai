"""Central configuration management for PlantSathi AI.

Defines all paths, model identifiers, hyperparameters, and privacy boundaries.
Loads from environment variables / .env with sensible industrial defaults.
"""

from pathlib import Path
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings and runtime parameters."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Base Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    DATA_DIR: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "data")
    DOCUMENTS_DIR: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "data" / "documents")
    PROCESSED_DIR: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "data" / "processed")
    CHROMA_DIR: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "data" / "chroma_db")
    APP_DB_DIR: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "data" / "app_db")
    LOGS_DIR: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "logs")
    METADATA_DB_PATH: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "data" / "app_db" / "plantsathi_metadata.sqlite3")
    AUDIO_IN_DIR: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "data" / "audio_in")
    AUDIO_OUT_DIR: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "data" / "audio_out")

    # Local Ollama Inference
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    LLM_MODEL: str = "qwen3:4b-instruct"
    EMBEDDING_MODEL: str = "bge-m3"
    OLLAMA_TIMEOUT_SECONDS: int = 120

    # RAG & Chunking Parameters
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 120
    TOP_K_RETRIEVAL: int = 5
    GENERATION_TEMPERATURE: float = 0.2
    CHROMA_COLLECTION_NAME: str = "industrial_knowledge_base"

    # Offline Voice Processing (STT & TTS)
    STT_MODEL_SIZE: str = "base"
    STT_DEVICE: str = "cpu"
    STT_COMPUTE_TYPE: str = "int8"
    STT_BEAM_SIZE: int = 5
    VOICE_AUDIO_MAX_SIZE_MB: int = 25
    VOICE_MAX_DURATION_SECONDS: int = 120
    DEFAULT_SPEECH_LANGUAGE: str = "auto"
    ENABLE_TTS: bool = True
    AUTO_PLAY_TTS: bool = False

    # Real-Time Streaming & Silence Detection (VAD)
    VOICE_STREAM_HOST: str = "127.0.0.1"
    VOICE_STREAM_PORT: int = 8503
    VOICE_SILENCE_THRESHOLD_SECONDS: float = 1.2
    VOICE_ENERGY_THRESHOLD: float = 0.015
    VOICE_CHUNK_DURATION_MS: int = 250
    VOICE_CONTINUOUS_MODE_DEFAULT: bool = False

    # Ingestion & Security
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: List[str] = [".pdf"]
    LOCAL_ONLY_ENFORCED: bool = True

    # Logging
    LOG_LEVEL: str = "INFO"

    def ensure_directories(self) -> None:
        """Ensure all required runtime data and log directories exist."""
        for path in [
            self.DATA_DIR,
            self.DOCUMENTS_DIR,
            self.PROCESSED_DIR,
            self.CHROMA_DIR,
            self.APP_DB_DIR,
            self.LOGS_DIR,
            self.AUDIO_IN_DIR,
            self.AUDIO_OUT_DIR,
        ]:
            path.mkdir(parents=True, exist_ok=True)


# Global singleton instance
settings = Settings()
settings.ensure_directories()
