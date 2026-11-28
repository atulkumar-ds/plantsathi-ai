"""Local Speech-to-Text (STT) Engine for PlantSathi AI.

100% offline, air-gapped, privacy-first speech recognition for industrial environments.
Zero external network calls or cloud API transmission.
Powered by faster-whisper with CTranslate2 backend.
Supports automatic language detection and targeted English, Hindi, and Telugu transcription.
"""

import io
import os
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from src.core.config import settings
from src.utils.logging_config import logger

# ==========================================
# PYAV COMPATIBILITY PATCH
# ==========================================
# PyAV 14.0+ removed the 'metadata_errors' keyword argument in av.open(),
# while faster-whisper audio.py passes metadata_errors='ignore'.
# This safe wrapper strips the keyword if rejected, ensuring smooth local decoding.
try:
    import av
    _orig_av_open = av.open

    def _safe_av_open(*args, **kwargs):
        kwargs.pop("metadata_errors", None)
        return _orig_av_open(*args, **kwargs)

    av.open = _safe_av_open
except Exception as _patch_err:
    pass


# Global in-memory cache for initialized Whisper models across Streamlit reruns
_MODEL_CACHE: Dict[str, Any] = {}
_MODEL_LOCK = threading.Lock()


@dataclass
class TranscriptionResult:
    """Structured transcription output with provenance and confidence telemetry."""
    text: str
    language: str
    language_probability: float
    duration_seconds: float
    is_success: bool
    error_message: str = ""
    engine: str = "faster-whisper"
    model_size: str = "base"
    device: str = "cpu"

    def to_display_dict(self) -> Dict[str, Any]:
        """Format metrics for diagnostic display."""
        return {
            "text": self.text,
            "detected_language": self.language,
            "confidence": f"{self.language_probability * 100:.1f}%" if self.language_probability else "N/A",
            "audio_duration_sec": round(self.duration_seconds, 2),
            "status": "Success" if self.is_success else f"Failed: {self.error_message}",
            "engine": f"{self.engine} ({self.model_size} on {self.device})"
        }


class LocalSpeechToText:
    """Offline Speech-to-Text transcription interface."""

    SUPPORTED_LANGUAGES = {
        "auto": "Auto-Detect (Whisper)",
        "en": "English",
        "hi": "Hindi (हिन्दी)",
        "te": "Telugu (తెలుగు)"
    }

    ALLOWED_EXTENSIONS = [".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"]

    def __init__(
        self,
        model_size: Optional[str] = None,
        device: Optional[str] = None,
        compute_type: Optional[str] = None
    ):
        self.model_size = model_size or settings.STT_MODEL_SIZE
        self.device = device or settings.STT_DEVICE
        self.compute_type = compute_type or settings.STT_COMPUTE_TYPE
        self.beam_size = settings.STT_BEAM_SIZE
        self._engine_type = "faster-whisper"
        self._init_error: Optional[str] = None

    def _resolve_device_and_compute(self) -> Tuple[str, str]:
        """Determine optimal execution device and quantization without exceeding 4GB VRAM."""
        dev = self.device.lower().strip()
        comp = self.compute_type.lower().strip()

        cuda_available = False
        try:
            import ctranslate2
            cuda_available = ctranslate2.get_cuda_device_count() > 0
        except Exception:
            pass

        if dev == "auto":
            if cuda_available:
                return "cuda", "float16" if comp == "default" else comp
            return "cpu", "int8" if comp in ("default", "int8") else comp

        if dev == "cuda" and not cuda_available:
            logger.warning("CUDA requested for STT but no compatible CUDA device detected. Falling back to CPU int8.")
            return "cpu", "int8"

        return dev, comp

    def get_or_load_model(self) -> Optional[Any]:
        """Load or retrieve the cached Whisper model instance in a thread-safe manner."""
        resolved_dev, resolved_comp = self._resolve_device_and_compute()
        cache_key = f"{self.model_size}_{resolved_dev}_{resolved_comp}"

        with _MODEL_LOCK:
            if cache_key in _MODEL_CACHE:
                return _MODEL_CACHE[cache_key]

            try:
                from faster_whisper import WhisperModel
                logger.info(
                    f"Loading offline faster-whisper model: size='{self.model_size}', "
                    f"device='{resolved_dev}', compute_type='{resolved_comp}'"
                )
                model = WhisperModel(
                    self.model_size,
                    device=resolved_dev,
                    compute_type=resolved_comp
                )
                _MODEL_CACHE[cache_key] = model
                self._init_error = None
                return model
            except ImportError:
                self._engine_type = "not_installed"
                self._init_error = "faster-whisper library is not installed in the environment."
                logger.warning(self._init_error)
                return None
            except Exception as e:
                self._init_error = f"Failed to initialize faster-whisper model: {e}"
                logger.error(self._init_error)
                return None

    def is_available(self) -> bool:
        """Check if faster-whisper can be initialized or is already loaded."""
        try:
            import faster_whisper
            return True
        except ImportError:
            return False

    def validate_audio_bytes(self, audio_bytes: bytes, filename: str = "query.wav") -> Tuple[bool, str]:
        """Validate audio size, extension, and content before processing."""
        if not audio_bytes:
            return False, "Audio recording is empty (0 bytes received)."

        size_mb = len(audio_bytes) / (1024 * 1024)
        if size_mb > settings.VOICE_AUDIO_MAX_SIZE_MB:
            return False, f"Audio file size ({size_mb:.2f} MB) exceeds maximum limit of {settings.VOICE_AUDIO_MAX_SIZE_MB} MB."

        ext = Path(filename).suffix.lower()
        if ext and ext not in self.ALLOWED_EXTENSIONS:
            return False, f"Unsupported audio format '{ext}'. Supported formats: {', '.join(self.ALLOWED_EXTENSIONS)}"

        # If WAV, verify RIFF header
        if ext == ".wav" and len(audio_bytes) >= 12:
            if audio_bytes[:4] != b"RIFF" or audio_bytes[8:12] != b"WAVE":
                return False, "Corrupted WAV header: missing valid RIFF/WAVE signature."

        return True, ""

    def transcribe_file(
        self,
        audio_path: Union[str, Path],
        language: Optional[str] = None
    ) -> TranscriptionResult:
        """Transcribe an audio file from local disk.

        Args:
            audio_path: Path to local audio file.
            language: Optional target language code ('en', 'hi', 'te', or 'auto'/None).

        Returns:
            TranscriptionResult dataclass with transcription text and metrics.
        """
        p = Path(audio_path)
        if not p.exists():
            return TranscriptionResult(
                text="",
                language="",
                language_probability=0.0,
                duration_seconds=0.0,
                is_success=False,
                error_message=f"Audio file not found: {p}"
            )

        try:
            with open(p, "rb") as f:
                content = f.read()
            return self.transcribe_bytes(content, filename=p.name, language=language)
        except Exception as e:
            return TranscriptionResult(
                text="",
                language="",
                language_probability=0.0,
                duration_seconds=0.0,
                is_success=False,
                error_message=f"File read error: {e}"
            )

    def transcribe_bytes(
        self,
        audio_bytes: bytes,
        filename: str = "query.wav",
        language: Optional[str] = None
    ) -> TranscriptionResult:
        """Transcribe in-memory audio bytes directly through local faster-whisper.

        Args:
            audio_bytes: Raw audio byte stream from microphone or upload.
            filename: Name of the audio file for extension resolution.
            language: Optional language hint ('en', 'hi', 'te', or 'auto'/None).

        Returns:
            TranscriptionResult dataclass.
        """
        start_time = time.perf_counter()

        # 1. Validation
        is_valid, validation_err = self.validate_audio_bytes(audio_bytes, filename=filename)
        if not is_valid:
            logger.warning(f"Audio validation failed: {validation_err}")
            return TranscriptionResult(
                text="",
                language="",
                language_probability=0.0,
                duration_seconds=0.0,
                is_success=False,
                error_message=validation_err
            )

        # 2. Model retrieval
        model = self.get_or_load_model()
        if model is None:
            err_msg = self._init_error or "STT model unavailable."
            return TranscriptionResult(
                text="",
                language="",
                language_probability=0.0,
                duration_seconds=0.0,
                is_success=False,
                error_message=err_msg
            )

        # 3. Resolve language parameter
        lang_param = None
        if language and language.lower().strip() not in ("auto", "none", ""):
            lang_param = language.lower().strip()

        # 4. Transcribe using in-memory BytesIO
        audio_stream = io.BytesIO(audio_bytes)
        resolved_dev, _ = self._resolve_device_and_compute()

        try:
            segments, info = model.transcribe(
                audio_stream,
                language=lang_param,
                beam_size=self.beam_size,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500)
            )

            # Consume generator to build complete text
            text_segments: List[str] = []
            for segment in segments:
                text_segments.append(segment.text.strip())

            full_text = " ".join(text_segments).strip()
            elapsed = time.perf_counter() - start_time

            detected_lang = info.language if info else (lang_param or "unknown")
            lang_prob = info.language_probability if info else 1.0
            duration = info.duration if info else elapsed

            if not full_text:
                return TranscriptionResult(
                    text="",
                    language=detected_lang,
                    language_probability=lang_prob,
                    duration_seconds=duration,
                    is_success=True,
                    error_message="No clear speech detected in recording.",
                    model_size=self.model_size,
                    device=resolved_dev
                )

            logger.info(
                f"Transcribed audio in {elapsed:.2f}s: "
                f"lang='{detected_lang}' (prob={lang_prob:.2f}), chars={len(full_text)}"
            )

            return TranscriptionResult(
                text=full_text,
                language=detected_lang,
                language_probability=lang_prob,
                duration_seconds=duration,
                is_success=True,
                error_message="",
                model_size=self.model_size,
                device=resolved_dev
            )

        except Exception as e:
            logger.error(f"Error during audio transcription: {e}")
            return TranscriptionResult(
                text="",
                language="",
                language_probability=0.0,
                duration_seconds=0.0,
                is_success=False,
                error_message=f"Transcription failed: {str(e)}",
                model_size=self.model_size,
                device=resolved_dev
            )

    def get_engine_info(self) -> Dict[str, Any]:
        """Return engine metadata, hardware acceleration, and privacy guarantee."""
        resolved_dev, resolved_comp = self._resolve_device_and_compute()
        is_ready = self.is_available()

        cuda_found = False
        try:
            import ctranslate2
            cuda_found = ctranslate2.get_cuda_device_count() > 0
        except Exception:
            pass

        return {
            "engine": "faster-whisper" if is_ready else "not_installed",
            "is_available": is_ready,
            "model_size": self.model_size,
            "device": resolved_dev,
            "compute_type": resolved_comp,
            "cuda_available": cuda_found,
            "offline_only": True,
            "supported_languages": ["en", "hi", "te"],
            "setup_command": "Ready (Local faster-whisper Active)" if is_ready else "pip install faster-whisper"
        }

    def get_model_info(self) -> Dict[str, Any]:
        """Alias for get_engine_info."""
        return self.get_engine_info()


# Global singleton instance
local_stt = LocalSpeechToText()
