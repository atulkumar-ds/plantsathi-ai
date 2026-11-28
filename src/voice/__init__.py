"""Voice interface modules for PlantSathi AI (100% local and offline)."""

from src.voice.speech_to_text import local_stt, LocalSpeechToText, TranscriptionResult
from src.voice.text_to_speech import local_tts, LocalTextToSpeech
from src.voice.voice_copilot import voice_copilot, VoiceCopilot, VoiceRAGResponse
from src.voice.streaming_transcriber import StreamingTranscriber, StreamingAudioBuffer, LiveTranscriptUpdate
from src.voice.voice_stream_server import voice_stream_server, VoiceStreamServer

__all__ = [
    "local_stt",
    "LocalSpeechToText",
    "TranscriptionResult",
    "local_tts",
    "LocalTextToSpeech",
    "voice_copilot",
    "VoiceCopilot",
    "VoiceRAGResponse",
    "StreamingTranscriber",
    "StreamingAudioBuffer",
    "LiveTranscriptUpdate",
    "voice_stream_server",
    "VoiceStreamServer"
]
