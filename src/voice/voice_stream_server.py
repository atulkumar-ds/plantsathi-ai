"""Local Streaming Voice Server for PlantSathi AI.

Runs a dedicated, 100% offline, loopback-only WebSocket daemon (127.0.0.1:8503).
Provides real-time bidirectional streaming between browser Web Audio and faster-whisper.

Coordinates:
- In-memory 16kHz PCM streaming reception.
- Real-time partial transcript streaming (< 200ms latency).
- Silence-based end-of-speech detection (VAD).
- Automatic single-submission to grounded RAG pipeline.
- Non-blocking offline TTS speech synthesis with browser base64 audio streaming.
- Optional continuous conversation loop with microphone suppression during playback.
"""

import asyncio
import base64
import json
import re
import socket
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional, Set
import websockets
from websockets.server import ServerConnection

from src.core.config import settings
from src.rag.pipeline import rag_pipeline
from src.security.privacy import PrivacyGuard, SecurityException
from src.utils.logging_config import logger
from src.voice.streaming_transcriber import LiveTranscriptUpdate, StreamingTranscriber
from src.voice.text_to_speech import local_tts


# Allowed local origins for WebSocket handshakes
LOCAL_ORIGINS = [
    re.compile(r"^https?://(127\.0\.0\.1|localhost)(:\d+)?$"),
    None  # Non-browser clients or direct sockets without Origin header
]


class VoiceStreamSession:
    """Manages state for an active streaming voice session."""

    def __init__(
        self,
        websocket: ServerConnection,
        loop: asyncio.AbstractEventLoop
    ):
        self.ws = websocket
        self.loop = loop
        self.session_id = f"sess_{int(time.time()*1000) & 0xFFFFFFFF}"

        # Configuration options requested by client
        self.language = "auto"
        self.response_language = "en"
        self.auto_submit = True
        self.auto_speak = True
        self.continuous_mode = False
        self.doc_scope = "All Documents"

        # Transcription engine
        self.transcriber = StreamingTranscriber(
            language=self.language,
            silence_timeout_sec=settings.VOICE_SILENCE_THRESHOLD_SECONDS,
            energy_threshold=settings.VOICE_ENERGY_THRESHOLD
        )
        self.transcriber.on_partial_callback = self._on_transcriber_partial
        self.transcriber.on_final_callback = self._on_transcriber_final

        self.is_processing_rag = False
        self.is_speaking = False

    def send_json(self, payload: Dict[str, Any]) -> None:
        """Thread-safe dispatch of JSON message to WebSocket client."""
        if not self.ws or not self.loop.is_running():
            return
        msg = json.dumps(payload)
        asyncio.run_coroutine_threadsafe(self._safe_send(msg), self.loop)

    async def _safe_send(self, message: str) -> None:
        try:
            await self.ws.send(message)
        except Exception as e:
            logger.debug(f"Failed to send WebSocket message: {e}")

    def _on_transcriber_partial(self, update: LiveTranscriptUpdate) -> None:
        """Callback from background transcriber when new partial text is ready."""
        self.send_json({
            "type": "partial_transcript",
            "text": update.text,
            "language": update.language,
            "confidence": round(update.language_prob, 3),
            "silence_sec": round(update.silence_duration, 2),
            "speech_sec": round(update.speech_duration, 2),
            "rms": round(update.rms_energy, 4),
            "is_final": False
        })

    def _on_transcriber_final(self, update: LiveTranscriptUpdate) -> None:
        """Callback when silence detector concludes user finished speaking."""
        final_text = update.text.strip()
        self.send_json({
            "type": "final_transcript",
            "text": final_text,
            "language": update.language,
            "confidence": round(update.language_prob, 3),
            "speech_sec": round(update.speech_duration, 2),
            "is_final": True,
            "auto_submitting": self.auto_submit and bool(final_text)
        })

        if self.auto_submit and final_text:
            # Trigger RAG pipeline execution in background
            self.loop.create_task(self.execute_rag_pipeline(final_text))

    async def execute_rag_pipeline(self, question: str) -> None:
        """Execute grounded RAG and local TTS synthesis without blocking event loop."""
        if self.is_processing_rag:
            return

        self.is_processing_rag = True
        self.send_json({
            "type": "rag_status",
            "status": "searching",
            "message": "Searching indexed manuals with BGE-M3..."
        })

        try:
            # Filter metadata
            filter_meta = None
            if self.doc_scope and self.doc_scope != "All Documents":
                filter_meta = {"document_name": self.doc_scope}

            # Map language code
            lang_code = "en"
            if "hindi" in self.response_language.lower() or self.response_language == "hi":
                lang_code = "hi"
            elif "telugu" in self.response_language.lower() or self.response_language == "te":
                lang_code = "te"

            # Execute RAG query in worker thread to prevent blocking event loop
            rag_resp = await asyncio.to_thread(
                rag_pipeline.answer_question,
                question=question,
                language=lang_code,
                top_k=settings.TOP_K_RETRIEVAL,
                filter_metadata=filter_meta
            )

            citations_data = [
                {
                    "source_id": c.source_id,
                    "document_name": c.document_name,
                    "page_number": c.page_number,
                    "similarity": round(c.similarity, 4),
                    "snippet": c.snippet
                }
                for c in rag_resp.citations
            ]

            # Emit RAG Answer event
            self.send_json({
                "type": "rag_answer",
                "question": question,
                "answer": rag_resp.answer,
                "citations": citations_data,
                "has_evidence": rag_resp.has_evidence,
                "latency_ms": round(rag_resp.latency_ms, 1),
                "language": rag_resp.language,
                "warning": rag_resp.warning_message
            })

            # Check if spoken answer requested
            if self.auto_speak and local_tts.is_available() and rag_resp.has_evidence:
                self.is_speaking = True
                self.send_json({
                    "type": "tts_status",
                    "status": "synthesizing",
                    "message": "Synthesizing spoken answer with Windows SAPI5..."
                })

                wav_path = await asyncio.to_thread(local_tts.synthesize_to_wav, rag_resp.answer)
                compat = local_tts.check_language_compatibility(rag_resp.answer)

                if wav_path and wav_path.exists():
                    with open(wav_path, "rb") as f:
                        audio_bytes = f.read()
                    audio_b64 = base64.b64encode(audio_bytes).decode("ascii")

                    self.send_json({
                        "type": "audio_ready",
                        "audio_b64": audio_b64,
                        "format": "audio/wav",
                        "size_bytes": len(audio_bytes),
                        "compat": compat,
                        "continuous_mode": self.continuous_mode
                    })
                else:
                    self.send_json({
                        "type": "tts_status",
                        "status": "failed",
                        "message": "Local speech synthesis did not generate audio."
                    })
                    self.is_speaking = False

        except Exception as e:
            logger.error(f"Error during streaming RAG execution: {e}")
            self.send_json({
                "type": "rag_error",
                "message": f"Knowledge base processing failed: {str(e)}"
            })
        finally:
            self.is_processing_rag = False

    def close(self) -> None:
        """Release session resources."""
        if self.transcriber:
            self.transcriber.stop()
        self.is_processing_rag = False
        self.is_speaking = False


class VoiceStreamServer:
    """Manages the background async WebSocket server on 127.0.0.1:8503."""

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None
    ):
        self.host = host or settings.VOICE_STREAM_HOST
        self.port = port or settings.VOICE_STREAM_PORT

        # Enforce loopback privacy boundary (strictly 127.0.0.1 or localhost, never 0.0.0.0 or LAN)
        if self.host not in {"127.0.0.1", "localhost", "::1"}:
            error_msg = f"PRIVACY VIOLATION: Voice streaming server must bind to local loopback (127.0.0.1 or localhost), got '{self.host}'"
            logger.critical(error_msg)
            raise SecurityException(error_msg)

        PrivacyGuard.validate_local_endpoint(f"http://{self.host}:{self.port}")

        self._server = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._active_sessions: Set[VoiceStreamSession] = set()

    def is_port_in_use(self) -> bool:
        """Check if port is already bound locally."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex((self.host, self.port)) == 0

    def start(self) -> bool:
        """Start WebSocket server in dedicated daemon thread."""
        if self.is_running():
            logger.info(f"VoiceStreamServer already running on ws://{self.host}:{self.port}")
            return True

        if self.is_port_in_use():
            logger.info(f"Port {self.port} is already in use by local voice daemon.")
            return True

        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_server_thread,
            daemon=True,
            name="VoiceStreamServerThread"
        )
        self._thread.start()

        # Wait up to 3s for server socket to bind
        for _ in range(30):
            time.sleep(0.1)
            if self.is_port_in_use():
                logger.info(f"VoiceStreamServer successfully running on ws://{self.host}:{self.port}")
                return True

        logger.warning("VoiceStreamServer startup timed out.")
        return False

    def _run_server_thread(self) -> None:
        """Event loop thread entry point."""
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)

        async def _main():
            async with websockets.serve(
                self._handle_connection,
                self.host,
                self.port,
                origins=LOCAL_ORIGINS,
                max_size=10 * 1024 * 1024,  # Max 10MB per message
                ping_interval=20,
                ping_timeout=20
            ) as server:
                self._server = server
                while not self._stop_event.is_set():
                    await asyncio.sleep(0.5)

        try:
            self._loop.run_until_complete(_main())
        except Exception as e:
            logger.error(f"VoiceStreamServer thread stopped with error: {e}")
        finally:
            self._loop.close()

    async def _handle_connection(self, websocket: ServerConnection) -> None:
        """Handle incoming WebSocket connection from browser."""
        # Validate origin for security
        origin = websocket.request.headers.get("Origin")
        if origin and not any(
            pattern.match(origin) if isinstance(pattern, re.Pattern) else pattern == origin
            for pattern in LOCAL_ORIGINS if pattern is not None
        ):
            logger.warning(f"Rejected non-local WebSocket connection from origin: '{origin}'")
            await websocket.close(1008, "Foreign origin rejected by loopback security policy.")
            return

        session = VoiceStreamSession(websocket, self._loop)
        self._active_sessions.add(session)
        logger.info(f"Client connected to voice stream (Session {session.session_id})")

        try:
            await websocket.send(json.dumps({
                "type": "connected",
                "message": f"Connected to PlantSathi Local Voice Server ({self.host}:{self.port})",
                "session_id": session.session_id,
                "offline_enforced": True
            }))

            async for message in websocket:
                if isinstance(message, bytes):
                    # Binary message: Raw 16-bit PCM audio chunk from microphone
                    session.transcriber.feed_pcm16_chunk(message)

                elif isinstance(message, str):
                    # Text message: JSON control payload
                    try:
                        data = json.loads(message)
                        action = data.get("action", "")

                        if action == "start":
                            session.language = data.get("language", "auto")
                            session.response_language = data.get("response_language", "en")
                            session.auto_submit = data.get("auto_submit", True)
                            session.auto_speak = data.get("auto_speak", True)
                            session.continuous_mode = data.get("continuous_mode", False)
                            session.doc_scope = data.get("doc_scope", "All Documents")
                            session.transcriber.language = session.language
                            session.transcriber.start()
                            session.send_json({"type": "state_change", "state": "listening"})

                        elif action == "stop":
                            session.transcriber.stop()
                            session.send_json({"type": "state_change", "state": "idle"})

                        elif action == "reset":
                            session.transcriber.reset()
                            session.send_json({"type": "state_change", "state": "idle"})

                        elif action == "submit_query":
                            # Direct submission of question (e.g., edited transcript)
                            query = data.get("query", "").strip()
                            if query:
                                self._loop.create_task(session.execute_rag_pipeline(query))

                        elif action == "tts_playback_finished":
                            # Browser finished speaking: if continuous conversation is active, resume listening!
                            session.is_speaking = False
                            if session.continuous_mode:
                                session.transcriber.reset()
                                session.transcriber.start()
                                session.send_json({"type": "state_change", "state": "listening", "continuous_resumed": True})

                    except json.JSONDecodeError:
                        logger.warning("Received invalid JSON payload on voice stream.")

        except websockets.exceptions.ConnectionClosed:
            logger.info(f"Voice stream client disconnected (Session {session.session_id})")
        finally:
            session.close()
            self._active_sessions.discard(session)

    def is_running(self) -> bool:
        """Check if server thread is alive and port is responding."""
        return self._thread is not None and self._thread.is_alive() and self.is_port_in_use()

    def stop(self) -> None:
        """Signal server shutdown."""
        self._stop_event.set()
        for sess in list(self._active_sessions):
            sess.close()
        self._active_sessions.clear()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        logger.info("VoiceStreamServer stopped.")


# Global singleton instance
voice_stream_server = VoiceStreamServer()
