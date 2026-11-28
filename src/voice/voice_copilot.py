"""Voice-Enabled Industrial Copilot for PlantSathi AI.

Coordinates:
  Direct Microphone / Audio Ingestion
  -> Local faster-whisper Transcription (Offline STT)
  -> Confirmation / Review Step
  -> Grounded RAG Pipeline (BGE-M3 + ChromaDB + local Qwen3)
  -> Citation Validation
  -> Local Speech Synthesis (Windows SAPI5 Offline TTS)
  -> Browser Playback

100% offline and air-gapped: zero cloud APIs and zero external data egress.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

from src.core.config import settings
from src.rag.pipeline import rag_pipeline, RAGResponse
from src.voice.speech_to_text import local_stt, LocalSpeechToText, TranscriptionResult
from src.voice.text_to_speech import local_tts, LocalTextToSpeech
from src.utils.logging_config import logger


@dataclass
class VoiceRAGResponse:
    """Structured response from voice-enabled industrial RAG."""
    transcribed_query: str
    rag_response: RAGResponse
    audio_output_path: Optional[Path] = None
    has_audio: bool = False
    transcription_result: Optional[TranscriptionResult] = None
    tts_compatibility: Dict[str, Any] = field(default_factory=dict)
    warning_message: str = ""

    def get_summary(self) -> str:
        """Formatted summary with citations and audio status."""
        text = self.rag_response.get_full_response_text()
        if self.has_audio and self.audio_output_path:
            text += f"\n\n🔊 *Local Audio Synthesized: {self.audio_output_path.name}*"
        return text


class VoiceCopilot:
    """Orchestrates local speech input, grounded RAG answering, and local spoken output."""

    def __init__(
        self,
        stt_engine: Optional[LocalSpeechToText] = None,
        tts_engine: Optional[LocalTextToSpeech] = None
    ):
        self.stt = stt_engine or local_stt
        self.tts = tts_engine or local_tts
        self.rag = rag_pipeline

    def is_tts_available(self) -> bool:
        """Check if local TTS is ready."""
        return self.tts.is_available()

    def is_stt_available(self) -> bool:
        """Check if local STT is ready."""
        return self.stt.is_available()

    def is_ready(self) -> bool:
        """Check if voice copilot is functional."""
        return self.is_tts_available() and self.is_stt_available()

    def get_system_status(self) -> Dict[str, Any]:
        """Return engine metadata and privacy guarantee for voice system."""
        return {
            "tts": self.tts.get_engine_info(),
            "stt": self.stt.get_engine_info(),
            "air_gapped": True
        }

    def transcribe_audio(
        self,
        audio_source: Union[str, Path, bytes],
        filename: str = "recording.wav",
        language: Optional[str] = None
    ) -> TranscriptionResult:
        """Step 1: Transcribe microphone recording or uploaded audio locally."""
        if isinstance(audio_source, (str, Path)):
            return self.stt.transcribe_file(audio_source, language=language)
        elif isinstance(audio_source, bytes):
            return self.stt.transcribe_bytes(audio_source, filename=filename, language=language)
        elif hasattr(audio_source, "read"):
            data = audio_source.read()
            name = getattr(audio_source, "name", filename)
            return self.stt.transcribe_bytes(data, filename=name, language=language)
        else:
            return TranscriptionResult(
                text="",
                language="",
                language_probability=0.0,
                duration_seconds=0.0,
                is_success=False,
                error_message=f"Unsupported audio source type: {type(audio_source)}"
            )

    def generate_rag_answer(
        self,
        question: str,
        language: str = "en",
        top_k: Optional[int] = None,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> RAGResponse:
        """Step 2: Submit confirmed question to existing grounded RAG pipeline."""
        return self.rag.answer_question(
            question=question,
            language=language,
            top_k=top_k,
            filter_metadata=filter_metadata
        )

    def synthesize_answer_speech(
        self,
        answer_text: str,
        filename: Optional[str] = None
    ) -> Tuple[Optional[Path], Dict[str, Any]]:
        """Step 3: Convert answer text into local speech audio with compatibility checks."""
        compat = self.tts.check_language_compatibility(answer_text)
        if not self.tts.is_available():
            return None, compat

        audio_path = self.tts.synthesize_to_wav(answer_text, filename=filename)
        return audio_path, compat

    def process_voice_query(
        self,
        audio_source: Union[str, Path, bytes, Any],
        filename: str = "voice_query.wav",
        speech_language: Optional[str] = None,
        response_language: str = "en",
        synthesize_voice_answer: bool = True,
        top_k: Optional[int] = None,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> VoiceRAGResponse:
        """End-to-end all-in-one pipeline: Audio In -> STT -> RAG -> TTS Out."""
        # 1. Transcribe audio locally
        trans_res = self.transcribe_audio(audio_source, filename=filename, language=speech_language)

        if not trans_res.is_success or not trans_res.text.strip():
            empty_rag = RAGResponse(
                question=trans_res.text or "[Empty or unparseable audio input]",
                answer=trans_res.error_message or "No speech was detected in the audio recording.",
                has_evidence=False
            )
            return VoiceRAGResponse(
                transcribed_query=trans_res.text,
                rag_response=empty_rag,
                has_audio=False,
                transcription_result=trans_res,
                warning_message=trans_res.error_message
            )

        # 2. Pass recognized question through RAG pipeline
        rag_resp = self.generate_rag_answer(
            question=trans_res.text,
            language=response_language,
            top_k=top_k,
            filter_metadata=filter_metadata
        )

        # 3. Optional local speech synthesis of the answer
        audio_path: Optional[Path] = None
        tts_compat: Dict[str, Any] = {}
        if synthesize_voice_answer and self.tts.is_available() and rag_resp.has_evidence:
            try:
                audio_path, tts_compat = self.synthesize_answer_speech(rag_resp.answer)
            except Exception as e:
                logger.warning(f"Voice synthesis skipped due to error: {e}")

        return VoiceRAGResponse(
            transcribed_query=trans_res.text,
            rag_response=rag_resp,
            audio_output_path=audio_path,
            has_audio=audio_path is not None and audio_path.exists(),
            transcription_result=trans_res,
            tts_compatibility=tts_compat
        )


# Global instance
voice_copilot = VoiceCopilot()
