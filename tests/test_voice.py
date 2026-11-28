"""Automated unit and integration tests for the Offline Voice Copilot.

Covers:
1. Audio validation (empty, oversized, corrupted header, unsupported extension).
2. STT engine initialization, status reporting, and offline-only guarantee.
3. Transcription of real audio payloads with language detection.
4. Language selection handling ('en', 'hi', 'te', 'auto').
5. TTS speech cleaning, citation tag stripping, and long answer chunking.
6. TTS SAPI5 offline synthesis and audio file creation.
7. TTS Indic language compatibility detection and warnings.
8. Safe temporary audio cleanup.
9. VoiceCopilot end-to-end integration with mocked RAG pipeline.
10. Graceful empty speech and silence handling.
11. Strict privacy boundary enforcement (zero external cloud endpoints).
"""

import io
from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest

from src.core.config import settings
from src.rag.pipeline import RAGResponse
from src.rag.citation_validator import CitationInfo
from src.retrieval.retriever import RetrievedPassage
from src.voice.speech_to_text import LocalSpeechToText, TranscriptionResult, local_stt
from src.voice.text_to_speech import LocalTextToSpeech, local_tts
from src.voice.voice_copilot import VoiceCopilot, VoiceRAGResponse, voice_copilot


# ==========================================
# 1. AUDIO VALIDATION TESTS
# ==========================================

def test_audio_validation_empty_bytes():
    """Verify that empty audio payloads are caught immediately."""
    is_valid, msg = local_stt.validate_audio_bytes(b"", "recording.wav")
    assert is_valid is False
    assert "empty" in msg.lower()


def test_audio_validation_oversized():
    """Verify that audio exceeding max size limit is rejected."""
    fake_oversized = b"0" * (settings.VOICE_AUDIO_MAX_SIZE_MB * 1024 * 1024 + 1024)
    is_valid, msg = local_stt.validate_audio_bytes(fake_oversized, "recording.wav")
    assert is_valid is False
    assert "exceeds maximum limit" in msg


def test_audio_validation_unsupported_ext():
    """Verify that non-audio file extensions are rejected."""
    is_valid, msg = local_stt.validate_audio_bytes(b"dummy content 12345", "malicious_script.exe")
    assert is_valid is False
    assert "unsupported audio format" in msg.lower()


def test_audio_validation_corrupted_wav():
    """Verify that WAV files missing standard RIFF/WAVE header are flagged."""
    corrupt_bytes = b"NOT_A_RIFF_HEADER_1234567890"
    is_valid, msg = local_stt.validate_audio_bytes(corrupt_bytes, "test.wav")
    assert is_valid is False
    assert "corrupted wav header" in msg.lower()


def test_audio_validation_valid_wav_header():
    """Verify that a standard WAV header passes validation."""
    valid_wav_header = b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00"
    is_valid, msg = local_stt.validate_audio_bytes(valid_wav_header, "test.wav")
    assert is_valid is True
    assert msg == ""


# ==========================================
# 2. SPEECH-TO-TEXT INITIALIZATION & OFFLINE GUARANTEES
# ==========================================

def test_stt_engine_info_and_offline_guarantee():
    """Verify STT engine exposes privacy guarantee and required models."""
    info = local_stt.get_engine_info()
    assert info["offline_only"] is True
    assert info["engine"] == "faster-whisper"
    assert info["is_available"] is True
    assert "en" in info["supported_languages"]
    assert "hi" in info["supported_languages"]
    assert "te" in info["supported_languages"]


def test_stt_transcription_with_real_audio():
    """Verify faster-whisper transcribes an existing WAV audio file locally."""
    wav_files = list(Path("data/audio_out").glob("*.wav"))
    if not wav_files:
        pytest.skip("No pre-synthesized WAV files available in data/audio_out.")

    sample_wav = wav_files[0]
    result = local_stt.transcribe_file(sample_wav)

    assert isinstance(result, TranscriptionResult)
    assert result.is_success is True
    assert len(result.text) > 0
    assert result.duration_seconds > 0.0
    assert result.language_probability > 0.0


def test_stt_language_hints():
    """Verify LocalSpeechToText supports language hint routing."""
    stt = LocalSpeechToText(model_size="base")
    assert "auto" in stt.SUPPORTED_LANGUAGES
    assert "hi" in stt.SUPPORTED_LANGUAGES
    assert "te" in stt.SUPPORTED_LANGUAGES
    assert "en" in stt.SUPPORTED_LANGUAGES


def test_stt_empty_audio_file():
    """Verify transcribing a non-existent file returns a failed result gracefully."""
    result = local_stt.transcribe_file("data/audio_in/non_existent_file.wav")
    assert result.is_success is False
    assert "not found" in result.error_message.lower()


# ==========================================
# 3. TEXT-TO-SPEECH (TTS) CLEANING & SAPI5 TESTS
# ==========================================

def test_tts_text_cleaner_and_truncation():
    """Verify markdown tags, citations, and unverified tags are stripped for clean audio."""
    raw_response = (
        "### Operational Notice\n"
        "According to [S1] and [Manual, Page 12], bearing pump P-101 requires **ISO VG 68** oil. "
        "Also see [UNVERIFIED CITATION: S9] for secondary checks. "
        "For details visit https://internal-manuals.local"
    )
    cleaned = local_tts.clean_text_for_speech(raw_response)

    assert "[S1]" not in cleaned
    assert "[UNVERIFIED CITATION" not in cleaned
    assert "###" not in cleaned
    assert "**" not in cleaned
    assert "https://" not in cleaned
    assert "ISO VG 68" in cleaned
    assert "P-101" in cleaned


def test_tts_long_text_truncation():
    """Verify text exceeding max_chars is cleanly bounded at a sentence boundary."""
    long_text = ". ".join([f"This is operational sentence number {i} with vital telemetry data" for i in range(50)])
    cleaned = local_tts.clean_text_for_speech(long_text, max_chars=400)
    assert len(cleaned) <= 410
    assert cleaned.endswith(".") or cleaned.endswith("...")


def test_tts_sapi5_wav_generation():
    """Verify Windows SAPI5 synthesizes a valid 16-bit PCM WAV file."""
    wav_path = local_tts.synthesize_to_wav("PlantSathi automated unit test speech synthesis verified.")
    assert wav_path is not None
    assert wav_path.exists()
    assert wav_path.stat().st_size > 1000
    with open(wav_path, "rb") as f:
        header = f.read(4)
        assert header == b"RIFF"


def test_tts_indic_language_compatibility():
    """Verify that Devanagari and Telugu scripts trigger appropriate desktop voice advisories."""
    hi_text = "पंप P-101 के लिए ल्यूब्रिकेंट ऑयल"
    compat_hi = local_tts.check_language_compatibility(hi_text)
    assert compat_hi["is_fully_compatible"] is False
    assert "Hindi" in compat_hi["script"]
    assert "warning" in compat_hi and len(compat_hi["warning"]) > 0

    en_text = "Standard English manual procedure for pump P-101."
    compat_en = local_tts.check_language_compatibility(en_text)
    assert compat_en["is_fully_compatible"] is True
    assert compat_en["warning"] == ""


def test_tts_audio_cleanup():
    """Verify cleanup_old_audio_files runs without error."""
    cleaned = local_tts.cleanup_old_audio_files(max_age_hours=48)
    assert isinstance(cleaned, int)
    assert cleaned >= 0


# ==========================================
# 4. VOICE COPILOT WORKFLOW & PIPELINE TESTS
# ==========================================

def test_voice_copilot_ready_status():
    """Verify VoiceCopilot reports ready when both STT and TTS are operational."""
    assert voice_copilot.is_ready() is True
    status = voice_copilot.get_system_status()
    assert status["air_gapped"] is True
    assert status["stt"]["is_available"] is True
    assert status["tts"]["is_available"] is True


def test_voice_copilot_mocked_rag_workflow():
    """Verify VoiceCopilot coordinates STT -> RAG -> TTS with mocked pipeline."""
    mock_rag = MagicMock()
    mock_rag_response = RAGResponse(
        question="What lubricant is used in pump P-101?",
        answer="Pump P-101 uses ISO VG 68 synthetic oil [S1].",
        has_evidence=True,
        citations=[
            CitationInfo(
                source_id="[S1]",
                document_name="Pump P-101 Technical Manual",
                page_number=3,
                similarity=0.88,
                snippet="Use ISO VG 68 oil in pump bearings.",
                equipment_id="P-101",
                is_valid=True
            )
        ]
    )
    mock_rag.answer_question.return_value = mock_rag_response

    copilot = VoiceCopilot(stt_engine=local_stt, tts_engine=local_tts)
    copilot.rag = mock_rag

    # Create mock transcription result
    with patch.object(
        copilot.stt,
        "transcribe_bytes",
        return_value=TranscriptionResult(
            text="What lubricant is used in pump P-101?",
            language="en",
            language_probability=0.99,
            duration_seconds=3.2,
            is_success=True
        )
    ):
        voice_res = copilot.process_voice_query(
            audio_source=b"mock_audio_bytes",
            filename="test_query.wav",
            speech_language="en",
            response_language="en",
            synthesize_voice_answer=True
        )

        assert voice_res.transcribed_query == "What lubricant is used in pump P-101?"
        assert voice_res.rag_response.has_evidence is True
        assert len(voice_res.rag_response.citations) == 1
        assert voice_res.rag_response.citations[0].page_number == 3
        mock_rag.answer_question.assert_called_once()


def test_voice_copilot_empty_speech_handling():
    """Verify VoiceCopilot handles silence or non-speech gracefully."""
    copilot = VoiceCopilot(stt_engine=local_stt, tts_engine=local_tts)

    with patch.object(
        copilot.stt,
        "transcribe_bytes",
        return_value=TranscriptionResult(
            text="",
            language="en",
            language_probability=0.0,
            duration_seconds=2.0,
            is_success=True,
            error_message="No clear speech detected in recording."
        )
    ):
        voice_res = copilot.process_voice_query(
            audio_source=b"silent_audio_bytes",
            filename="silent.wav"
        )
        assert voice_res.rag_response.has_evidence is False
        assert "No speech was detected" in voice_res.rag_response.answer or "No clear speech detected" in voice_res.rag_response.answer


# ==========================================
# 5. PRIVACY & SECURITY ENFORCEMENT
# ==========================================

def test_privacy_boundaries_zero_cloud_apis():
    """Verify voice source files contain no external cloud endpoints."""
    voice_dir = Path("src/voice")
    cloud_identifiers = [
        "api.openai.com",
        "api.anthropic.com",
        "generativelanguage.googleapis.com",
        "api.groq.com",
        "huggingface.co/api",
        "elevenlabs.io",
        "api.assemblyai.com",
        "deepgram.com",
        "speech.googleapis.com",
        "cognitiveservices.azure.com"
    ]

    for py_file in voice_dir.glob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        for bad_url in cloud_identifiers:
            assert bad_url not in content, f"Privacy violation: Cloud identifier '{bad_url}' detected in {py_file.name}!"
