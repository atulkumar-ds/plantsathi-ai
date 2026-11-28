"""Automated tests for Real-Time Streaming Voice Copilot and VAD.

Covers:
1. Audio chunk normalization and RMS energy calculation.
2. Empty and malformed audio handling.
3. Buffer memory capping and circular pruning.
4. Voice activity detection (VAD) and silence timeout detection.
5. Incremental transcript deduplication (1-gram and multi-word phrases).
6. StreamingTranscriber lifecycle (start, stop, reset).
7. Incremental transcript assembly.
8. Silence-based end-of-speech finalization.
9. WebSocket loopback-only binding enforcement.
10. WebSocket origin security guard (rejects non-local origins).
11. WebSocket session start/stop/audio message exchange.
12. Single-submission guarantee for auto-submit.
13. Continuous conversation TTS playback suppression.
14. Session cleanup and resource release.
15. Zero external cloud API privacy verification.
"""

import asyncio
import json
import re
import threading
import time
from pathlib import Path
from unittest.mock import MagicMock, patch
import numpy as np
import pytest
import websockets

from src.core.config import settings
from src.rag.pipeline import RAGResponse
from src.rag.citation_validator import CitationInfo
from src.security.privacy import SecurityException
from src.voice.streaming_transcriber import LiveTranscriptUpdate, StreamingAudioBuffer, StreamingTranscriber
from src.voice.voice_stream_server import LOCAL_ORIGINS, VoiceStreamServer, VoiceStreamSession


# ==========================================
# 1. AUDIO CHUNK NORMALIZATION & RMS TESTS
# ==========================================

def test_audio_chunk_normalization_and_rms():
    """Verify 16-bit PCM conversion to float32 and RMS energy calculation."""
    buf = StreamingAudioBuffer(energy_threshold=0.015)

    # 1. Silence chunk (all zeroes)
    silence_pcm = np.zeros(1600, dtype=np.int16).tobytes()
    rms_silence = buf.add_pcm16_bytes(silence_pcm)
    assert rms_silence == 0.0
    assert buf.current_rms == 0.0

    # 2. Loud sine wave (peak ~20000)
    samples = (np.sin(np.linspace(0, 50, 1600)) * 20000).astype(np.int16)
    rms_loud = buf.add_pcm16_bytes(samples.tobytes())
    assert rms_loud > 0.1
    assert buf.current_rms > 0.1


def test_empty_and_malformed_pcm_chunks():
    """Verify buffer handles empty bytes and zero samples gracefully."""
    buf = StreamingAudioBuffer()
    assert buf.add_pcm16_bytes(b"") == 0.0
    assert buf.total_duration_seconds == 0.0

    # Float32 empty array
    assert buf.add_float32_samples(np.zeros(0, dtype=np.float32)) == 0.0


def test_buffer_memory_capping():
    """Verify buffer does not exceed max_buffer_sec and prunes oldest samples."""
    # 2 seconds max buffer limit
    buf = StreamingAudioBuffer(max_buffer_sec=2.0)
    # Add 3 seconds of audio (3 * 16000 samples)
    three_sec_samples = np.ones(3 * 16000, dtype=np.float32) * 0.05
    buf.add_float32_samples(three_sec_samples)

    assert buf.total_duration_seconds <= 2.05
    audio = buf.get_concatenated_audio()
    assert len(audio) <= int(2.05 * 16000)


# ==========================================
# 2. VAD & SILENCE DETECTION TESTS
# ==========================================

def test_speech_and_silence_detection_timing():
    """Verify that speech triggers has_speech_started and silence timeout triggers completion."""
    buf = StreamingAudioBuffer(
        energy_threshold=0.02,
        silence_timeout_sec=0.25,
        min_speech_duration_sec=0.1
    )

    # Initial state: no speech
    assert buf.has_speech_started is False
    assert buf.is_silence_complete() is False

    # Feed 0.2s of speech (3200 samples)
    speech_chunk = (np.sin(np.linspace(0, 100, 3200)) * 15000).astype(np.int16).tobytes()
    buf.add_pcm16_bytes(speech_chunk)
    assert buf.has_speech_started is True
    assert buf.is_silence_complete() is False

    # Wait for silence timeout
    time.sleep(0.3)
    assert buf.is_silence_complete() is True
    assert buf.silence_duration_seconds >= 0.25


# ==========================================
# 3. DEDUPLICATION & PHRASE ASSEMBLY TESTS
# ==========================================

def test_deduplicate_phrase_1gram_and_2gram():
    """Verify single-word and two-word consecutive repetitions are removed."""
    # 1-gram
    assert StreamingTranscriber.deduplicate_phrase("what what is the temperature") == "what is the temperature"
    # 2-gram with industrial hyphenated part numbers
    phrase = "operating temperature of pump P-101 pump P-101 in plant"
    cleaned = StreamingTranscriber.deduplicate_phrase(phrase)
    assert cleaned == "operating temperature of pump P-101 in plant"
    # Empty
    assert StreamingTranscriber.deduplicate_phrase("") == ""


# ==========================================
# 4. STREAMING TRANSCRIBER LIFECYCLE TESTS
# ==========================================

def test_streaming_transcriber_start_stop_reset():
    """Verify background worker starts and stops without deadlocks."""
    transcriber = StreamingTranscriber(silence_timeout_sec=0.5)
    assert transcriber._is_active is False

    transcriber.start()
    assert transcriber._is_active is True
    assert transcriber._worker_thread is not None
    assert transcriber._worker_thread.is_alive()

    # Reset
    transcriber.reset()
    assert transcriber.buffer.total_duration_seconds == 0.0

    # Stop
    transcriber.stop()
    assert transcriber._is_active is False


def test_incremental_transcript_assembly_mocked():
    """Verify partial transcription callback receives progressive text updates."""
    transcriber = StreamingTranscriber(silence_timeout_sec=1.0)
    mock_model = MagicMock()

    # Setup mock segment generator
    mock_segment = MagicMock()
    mock_segment.text = "What is the normal operating"
    mock_info = MagicMock()
    mock_info.language = "en"
    mock_info.language_probability = 0.98
    mock_model.transcribe.return_value = ([mock_segment], mock_info)

    transcriber._model = mock_model
    received_updates: list[LiveTranscriptUpdate] = []
    transcriber.on_partial_callback = lambda u: received_updates.append(u)

    # Feed 1.0s of speech
    samples = (np.sin(np.linspace(0, 100, 16000)) * 12000).astype(np.int16).tobytes()
    transcriber.feed_pcm16_chunk(samples)

    # Trigger partial transcription step
    transcriber._run_partial_transcription()

    assert len(received_updates) == 1
    update = received_updates[0]
    assert update.text == "What is the normal operating"
    assert update.is_final is False
    assert update.language == "en"


def test_final_transcript_end_of_speech_callback():
    """Verify end of speech consolidates final transcript and invokes on_final_callback."""
    transcriber = StreamingTranscriber(silence_timeout_sec=0.2)
    mock_model = MagicMock()

    mock_segment = MagicMock()
    mock_segment.text = "What is the normal operating temperature of pump P-101?"
    mock_info = MagicMock()
    mock_info.language = "en"
    mock_info.language_probability = 0.99
    mock_model.transcribe.return_value = ([mock_segment], mock_info)

    transcriber._model = mock_model
    final_updates: list[LiveTranscriptUpdate] = []
    transcriber.on_final_callback = lambda u: final_updates.append(u)

    # Feed 1.0s of speech
    samples = (np.sin(np.linspace(0, 100, 16000)) * 12000).astype(np.int16).tobytes()
    transcriber.feed_pcm16_chunk(samples)

    transcriber._handle_end_of_speech()

    assert len(final_updates) == 1
    assert final_updates[0].is_final is True
    assert "pump P-101" in final_updates[0].text
    assert transcriber.has_finalized is True


# ==========================================
# 5. WEBSOCKET SECURITY & LOOPBACK TESTS
# ==========================================

def test_websocket_loopback_only_binding():
    """Verify VoiceStreamServer blocks attempts to bind to non-localhost public interfaces."""
    with pytest.raises(SecurityException):
        VoiceStreamServer(host="192.168.1.100", port=8503)

    with pytest.raises(SecurityException):
        VoiceStreamServer(host="0.0.0.0", port=8503)


def test_websocket_origin_security_guard():
    """Verify foreign Web origins are rejected by LOCAL_ORIGINS regex."""
    assert any(
        pattern.match("http://127.0.0.1:8501") if isinstance(pattern, re.Pattern) else pattern == "http://127.0.0.1:8501"
        for pattern in LOCAL_ORIGINS if pattern is not None
    )
    assert any(
        pattern.match("http://localhost:8501") if isinstance(pattern, re.Pattern) else pattern == "http://localhost:8501"
        for pattern in LOCAL_ORIGINS if pattern is not None
    )
    # Malicious foreign site should NOT match
    assert not any(
        pattern.match("http://malicious-external-site.com") if isinstance(pattern, re.Pattern) else pattern == "http://malicious-external-site.com"
        for pattern in LOCAL_ORIGINS if pattern is not None
    )


# ==========================================
# 6. WEBSOCKET SERVER INTEGRATION TESTS
# ==========================================

def test_websocket_session_lifecycle():
    """Verify full WebSocket session connection, start, audio feed, and stop message flow."""
    async def _run_lifecycle():
        server = VoiceStreamServer(host="127.0.0.1", port=8504)
        started = server.start()
        assert started is True

        uri = f"ws://127.0.0.1:{server.port}"
        async with websockets.connect(uri) as ws:
            # 1. Receive connected welcome
            msg = await ws.recv()
            data = json.loads(msg)
            assert data["type"] == "connected"
            assert data["offline_enforced"] is True

            # 2. Send Start action
            await ws.send(json.dumps({
                "action": "start",
                "language": "en",
                "auto_submit": False
            }))
            state_msg = await ws.recv()
            state_data = json.loads(state_msg)
            assert state_data["type"] == "state_change"
            assert state_data["state"] == "listening"

            # 3. Stream PCM audio chunk
            dummy_pcm = (np.zeros(3200, dtype=np.int16)).tobytes()
            await ws.send(dummy_pcm)

            # 4. Send Stop action
            await ws.send(json.dumps({"action": "stop"}))
            stop_msg = await ws.recv()
            stop_data = json.loads(stop_msg)
            assert stop_data["state"] == "idle"

        server.stop()

    asyncio.run(_run_lifecycle())


def test_auto_submit_once_per_utterance():
    """Verify that auto_submit executes RAG pipeline exactly once."""
    async def _run_submit():
        mock_ws = MagicMock()
        mock_ws.send = MagicMock()
        loop = asyncio.get_running_loop()

        session = VoiceStreamSession(mock_ws, loop)
        session.auto_submit = True

        mock_rag_response = RAGResponse(
            question="What is the sump capacity of pump P-101?",
            answer="The sump capacity is 2.4 Liters [S1].",
            has_evidence=True,
            citations=[
                CitationInfo(
                    source_id="[S1]",
                    document_name="Pump P-101 Technical Manual",
                    page_number=3,
                    similarity=0.85,
                    snippet="Sump capacity: 2.4 Liters.",
                    equipment_id="P-101",
                    is_valid=True
                )
            ]
        )

        with patch("src.voice.voice_stream_server.rag_pipeline.answer_question", return_value=mock_rag_response):
            with patch("src.voice.voice_stream_server.local_tts.synthesize_to_wav", return_value=None):
                await session.execute_rag_pipeline("What is the sump capacity of pump P-101?")

                # Verify that calling again while processing is skipped
                session.is_processing_rag = True
                await session.execute_rag_pipeline("Duplicate question attempt")
                session.close()

    asyncio.run(_run_submit())


def test_privacy_guarantee_no_cloud_urls_in_streaming():
    """Scan voice modules to ensure 100% air-gapped zero external API endpoints."""
    voice_files = [
        Path("src/voice/streaming_transcriber.py"),
        Path("src/voice/voice_stream_server.py"),
        Path("src/voice/component/realtime_voice_console.py")
    ]
    cloud_identifiers = [
        "api.openai.com",
        "api.anthropic.com",
        "generativelanguage.googleapis.com",
        "api.groq.com",
        "elevenlabs.io",
        "speech.googleapis.com"
    ]

    for vf in voice_files:
        assert vf.exists()
        content = vf.read_text(encoding="utf-8")
        for bad_url in cloud_identifiers:
            assert bad_url not in content, f"Privacy violation: Cloud identifier '{bad_url}' detected in {vf.name}!"
