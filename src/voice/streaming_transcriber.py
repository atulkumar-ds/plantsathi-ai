"""Streaming Speech-to-Text and Voice Activity Detection (VAD) Engine for PlantSathi AI.

Provides real-time incremental transcription using local faster-whisper.
Runs on CPU int8 (0 MB VRAM overhead, no CUDA DLL dependency).
Features:
- Live streaming audio buffering (16kHz mono PCM).
- RMS energy-based voice activity detection (VAD).
- Rolling audio window with repetition deduplication.
- Configurable silence detection for automatic end-of-speech finalization.
- Thread-safe non-blocking audio feeding.
"""

import io
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple, Union
import numpy as np

from src.core.config import settings
from src.utils.logging_config import logger
from src.voice.speech_to_text import local_stt


@dataclass
class LiveTranscriptUpdate:
    """Telemetry and partial transcript data emitted during streaming speech."""
    text: str
    is_final: bool
    language: str = "en"
    language_prob: float = 1.0
    silence_duration: float = 0.0
    speech_duration: float = 0.0
    rms_energy: float = 0.0
    state: str = "listening"  # listening, silent, finalizing, complete


class StreamingAudioBuffer:
    """Thread-safe circular in-memory buffer for streaming 16kHz mono audio."""

    SAMPLE_RATE = 16000

    def __init__(
        self,
        energy_threshold: float = 0.015,
        silence_timeout_sec: float = 1.2,
        min_speech_duration_sec: float = 0.35,
        max_buffer_sec: float = 60.0
    ):
        self.energy_threshold = energy_threshold
        self.silence_timeout_sec = silence_timeout_sec
        self.min_speech_duration_sec = min_speech_duration_sec
        self.max_samples = int(max_buffer_sec * self.SAMPLE_RATE)

        self._lock = threading.Lock()
        self._samples: List[np.ndarray] = []
        self._total_samples = 0

        # VAD Telemetry
        self.speech_samples_count = 0
        self.has_speech_started = False
        self.last_speech_time = 0.0
        self.start_time = 0.0
        self.current_rms = 0.0

    def add_pcm16_bytes(self, pcm_data: bytes) -> float:
        """Decode 16-bit signed PCM mono audio bytes and append to buffer."""
        if not pcm_data:
            return 0.0

        # Convert 16-bit PCM (little-endian) to float32 normalized [-1.0, 1.0]
        int16_arr = np.frombuffer(pcm_data, dtype=np.int16)
        if len(int16_arr) == 0:
            return 0.0

        float32_arr = int16_arr.astype(np.float32) / 32768.0
        return self.add_float32_samples(float32_arr)

    def add_float32_samples(self, samples: np.ndarray) -> float:
        """Add float32 audio samples and update VAD statistics."""
        with self._lock:
            now = time.time()
            if self.start_time == 0.0:
                self.start_time = now

            # Calculate RMS energy for this chunk
            rms = float(np.sqrt(np.mean(np.square(samples)))) if len(samples) > 0 else 0.0
            self.current_rms = rms

            # VAD logic
            is_speech_chunk = rms >= self.energy_threshold
            if is_speech_chunk:
                self.last_speech_time = now
                self.speech_samples_count += len(samples)
                speech_sec = self.speech_samples_count / self.SAMPLE_RATE
                if speech_sec >= self.min_speech_duration_sec:
                    self.has_speech_started = True

            # Append chunk
            self._samples.append(samples)
            self._total_samples += len(samples)

            # Cap max samples to prevent memory exhaustion
            if self._total_samples > self.max_samples:
                excess = self._total_samples - self.max_samples
                while self._samples and excess > 0:
                    first_len = len(self._samples[0])
                    if first_len <= excess:
                        excess -= first_len
                        self._total_samples -= first_len
                        self._samples.pop(0)
                    else:
                        self._samples[0] = self._samples[0][excess:]
                        self._total_samples -= excess
                        break

            return rms

    @property
    def total_duration_seconds(self) -> float:
        with self._lock:
            return self._total_samples / self.SAMPLE_RATE

    @property
    def silence_duration_seconds(self) -> float:
        with self._lock:
            if not self.has_speech_started or self.last_speech_time == 0.0:
                return 0.0
            return max(0.0, time.time() - self.last_speech_time)

    def is_silence_complete(self) -> bool:
        """Return True if user spoke and subsequently remained silent for threshold duration."""
        with self._lock:
            if not self.has_speech_started:
                return False
            silence_elapsed = time.time() - self.last_speech_time
            return silence_elapsed >= self.silence_timeout_sec

    def get_concatenated_audio(self) -> np.ndarray:
        """Return entire current utterance as a single 1D float32 numpy array."""
        with self._lock:
            if not self._samples:
                return np.zeros(0, dtype=np.float32)
            return np.concatenate(self._samples)

    def clear(self) -> None:
        """Reset buffer state for a new utterance."""
        with self._lock:
            self._samples.clear()
            self._total_samples = 0
            self.speech_samples_count = 0
            self.has_speech_started = False
            self.last_speech_time = 0.0
            self.start_time = 0.0
            self.current_rms = 0.0


class StreamingTranscriber:
    """Manages real-time incremental speech transcription using local faster-whisper."""

    def __init__(
        self,
        language: Optional[str] = None,
        silence_timeout_sec: Optional[float] = None,
        energy_threshold: Optional[float] = None
    ):
        self.language = language or settings.DEFAULT_SPEECH_LANGUAGE
        self.silence_timeout_sec = silence_timeout_sec or settings.VOICE_SILENCE_THRESHOLD_SECONDS
        self.energy_threshold = energy_threshold or settings.VOICE_ENERGY_THRESHOLD

        self.buffer = StreamingAudioBuffer(
            energy_threshold=self.energy_threshold,
            silence_timeout_sec=self.silence_timeout_sec
        )

        self._model = None
        self._lock = threading.Lock()
        self._is_active = False
        self._worker_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        # Telemetry & State
        self.last_final_transcript = ""
        self.current_partial_transcript = ""
        self.has_finalized = False
        self.detected_language = "en"
        self.detected_prob = 1.0

        # Callbacks (can be set by UI or WebSocket handler)
        self.on_partial_callback: Optional[Callable[[LiveTranscriptUpdate], None]] = None
        self.on_final_callback: Optional[Callable[[LiveTranscriptUpdate], None]] = None

    def _ensure_model(self) -> Any:
        """Retrieve local faster-whisper model."""
        if self._model is None:
            self._model = local_stt.get_or_load_model()
        return self._model

    def start(self) -> None:
        """Activate streaming session and start background inference worker."""
        with self._lock:
            if self._is_active:
                return

            self.buffer.clear()
            self._stop_event.clear()
            self._is_active = True
            self.has_finalized = False
            self.last_final_transcript = ""
            self.current_partial_transcript = ""

            self._worker_thread = threading.Thread(
                target=self._worker_loop,
                daemon=True,
                name="StreamingTranscriberWorker"
            )
            self._worker_thread.start()
            logger.info("Started StreamingTranscriber background worker.")

    def stop(self) -> None:
        """Stop background worker and deactivate streaming session."""
        with self._lock:
            self._is_active = False
            self._stop_event.set()

        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=1.5)
        logger.info("Stopped StreamingTranscriber.")

    def feed_pcm16_chunk(self, chunk_bytes: bytes) -> float:
        """Push a raw 16-bit PCM chunk from WebSocket into the buffer."""
        if not self._is_active:
            self.start()
        return self.buffer.add_pcm16_bytes(chunk_bytes)

    def _worker_loop(self) -> None:
        """Background loop executing incremental transcription and silence tracking."""
        last_transcribe_time = 0.0
        min_transcribe_interval = 0.5  # Run at most twice a second to prevent CPU starvation

        while not self._stop_event.is_set():
            time.sleep(0.08)
            now = time.time()

            # 1. Check for silence completion (End of Speech)
            if self.buffer.is_silence_complete() and not self.has_finalized:
                self._handle_end_of_speech()
                continue

            # 2. Check if we have speech and interval has passed for a partial update
            if self.buffer.has_speech_started and not self.has_finalized:
                if (now - last_transcribe_time) >= min_transcribe_interval:
                    self._run_partial_transcription()
                    last_transcribe_time = now

    def _run_partial_transcription(self) -> None:
        """Perform fast, greedy transcription on accumulated utterance."""
        audio = self.buffer.get_concatenated_audio()
        if len(audio) < int(0.5 * StreamingAudioBuffer.SAMPLE_RATE):
            return

        model = self._ensure_model()
        if model is None:
            return

        lang_param = None
        if self.language and self.language.lower().strip() not in ("auto", "none", ""):
            lang_param = self.language.lower().strip()

        try:
            # beam_size=1 (greedy) is ultra-fast for live streaming preview
            segments, info = model.transcribe(
                audio,
                language=lang_param,
                beam_size=1,
                temperature=0.0,
                vad_filter=False
            )

            texts = [s.text.strip() for s in segments if s.text.strip()]
            raw_text = " ".join(texts).strip()
            clean_text = self.deduplicate_phrase(raw_text)

            if info:
                self.detected_language = info.language
                self.detected_prob = info.language_probability

            if clean_text:
                self.current_partial_transcript = clean_text
                update = LiveTranscriptUpdate(
                    text=clean_text,
                    is_final=False,
                    language=self.detected_language,
                    language_prob=self.detected_prob,
                    silence_duration=self.buffer.silence_duration_seconds,
                    speech_duration=self.buffer.total_duration_seconds,
                    rms_energy=self.buffer.current_rms,
                    state="listening"
                )
                if self.on_partial_callback:
                    self.on_partial_callback(update)

        except Exception as e:
            logger.debug(f"Partial transcription non-fatal warning: {e}")

    def _handle_end_of_speech(self) -> None:
        """Consolidate final transcript with full beam size once silence is detected."""
        self.has_finalized = True
        audio = self.buffer.get_concatenated_audio()

        model = self._ensure_model()
        final_text = self.current_partial_transcript

        if model is not None and len(audio) >= int(0.4 * StreamingAudioBuffer.SAMPLE_RATE):
            lang_param = None
            if self.language and self.language.lower().strip() not in ("auto", "none", ""):
                lang_param = self.language.lower().strip()

            try:
                # Run full beam size for accurate final transcript
                segments, info = model.transcribe(
                    audio,
                    language=lang_param,
                    beam_size=settings.STT_BEAM_SIZE,
                    temperature=0.0
                )
                full_texts = [s.text.strip() for s in segments if s.text.strip()]
                candidate = self.deduplicate_phrase(" ".join(full_texts).strip())
                if candidate:
                    final_text = candidate
                if info:
                    self.detected_language = info.language
                    self.detected_prob = info.language_probability
            except Exception as e:
                logger.error(f"Error during final transcript consolidation: {e}")

        self.last_final_transcript = final_text
        logger.info(f"Finalized speech utterance: '{final_text}' (silence: {self.buffer.silence_duration_seconds:.2f}s)")

        update = LiveTranscriptUpdate(
            text=final_text,
            is_final=True,
            language=self.detected_language,
            language_prob=self.detected_prob,
            silence_duration=self.buffer.silence_duration_seconds,
            speech_duration=self.buffer.total_duration_seconds,
            rms_energy=self.buffer.current_rms,
            state="complete"
        )

        if self.on_final_callback:
            self.on_final_callback(update)

    @staticmethod
    def deduplicate_phrase(text: str) -> str:
        """Remove consecutive duplicate words and repetitive phrases."""
        tokens = text.strip().split()
        if not tokens:
            return ""

        # 1-gram consecutive deduplication
        res1: List[str] = []
        for t in tokens:
            if not res1 or t.lower() != res1[-1].lower():
                res1.append(t)

        # 2-gram consecutive phrase deduplication
        i = 0
        res2: List[str] = []
        while i < len(res1):
            if i + 3 < len(res1) and [x.lower() for x in res1[i:i+2]] == [x.lower() for x in res1[i+2:i+4]]:
                res2.extend(res1[i:i+2])
                i += 4
            else:
                res2.append(res1[i])
                i += 1

        return " ".join(res2)

    def reset(self) -> None:
        """Reset state and buffer without stopping worker."""
        with self._lock:
            self.buffer.clear()
            self.has_finalized = False
            self.last_final_transcript = ""
            self.current_partial_transcript = ""
