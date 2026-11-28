"""Local Text-to-Speech (TTS) Engine for PlantSathi AI.

100% offline, privacy-first speech synthesis using native local system synthesis (SAPI5).
Zero external network egress or third-party cloud audio APIs.
"""

import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from src.core.config import settings
from src.utils.logging_config import logger


class LocalTextToSpeech:
    """Offline Text-to-Speech engine."""

    def __init__(self, output_dir: Optional[Path] = None):
        self.output_dir = output_dir or settings.AUDIO_OUT_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._sapi_available = self._check_sapi_available()
        self._installed_voices = self._fetch_installed_voices() if self._sapi_available else []

    def _check_sapi_available(self) -> bool:
        """Check if Windows native speech synthesis is operational."""
        if os.name != "nt":
            return False
        try:
            cmd = [
                "powershell",
                "-NoProfile",
                "-Command",
                "Add-Type -AssemblyName System.Speech; [System.Speech.Synthesis.SpeechSynthesizer] | Out-Null; 'OK'"
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            return "OK" in res.stdout
        except Exception:
            return False

    def _fetch_installed_voices(self) -> List[str]:
        """Enumerate installed Windows SAPI5 voices."""
        try:
            ps_script = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$s.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name }; "
                "$s.Dispose();"
            )
            res = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                capture_output=True,
                text=True,
                timeout=6
            )
            if res.returncode == 0:
                voices = [v.strip() for v in res.stdout.strip().splitlines() if v.strip()]
                return voices
        except Exception:
            pass
        return ["Windows Default Voice"]

    def is_available(self) -> bool:
        """Return True if local speech synthesizer is available."""
        return self._sapi_available

    def clean_text_for_speech(self, text: str, max_chars: int = 800) -> str:
        """Strip markdown, citation tags, and code blocks for clean, audible speech."""
        if not text:
            return ""

        # Remove citation tags like [S1], [S2]
        cleaned = re.sub(r'\[S\d+\]', '', text, flags=re.IGNORECASE)
        # Remove unverified citation markers [UNVERIFIED CITATION: S#]
        cleaned = re.sub(r'\[UNVERIFIED CITATION:.*?\]', '', cleaned, flags=re.IGNORECASE)
        # Remove markdown links or bracketed citations [Manual, Page 12]
        cleaned = re.sub(r'\[.*?\]', '', cleaned)
        # Remove markdown headers and emphasis
        cleaned = re.sub(r'[#*_`~]', '', cleaned)
        # Remove URLs
        cleaned = re.sub(r'https?://\S+', '', cleaned)
        # Remove consecutive whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()

        # Handle long responses: truncate at sentence boundary before max_chars
        if len(cleaned) > max_chars:
            cutoff = cleaned[:max_chars].rfind('.')
            if cutoff > 200:
                cleaned = cleaned[:cutoff + 1]
            else:
                cleaned = cleaned[:max_chars].strip() + "..."

        return cleaned

    def check_language_compatibility(self, text: str) -> Dict[str, Any]:
        """Detect whether text contains non-Latin scripts (e.g. Devanagari, Telugu) and report capability."""
        has_hindi = bool(re.search(r'[\u0900-\u097F]', text))
        has_telugu = bool(re.search(r'[\u0C00-\u0C7F]', text))

        if has_hindi or has_telugu:
            script_name = "Hindi (Devanagari)" if has_hindi else "Telugu"
            return {
                "is_fully_compatible": False,
                "script": script_name,
                "warning": (
                    f"Windows SAPI5 offline voice engine is configured with English desktop voices ({', '.join(self._installed_voices)}). "
                    f"Spoken readout for {script_name} answers will verbalize numbers, codes (e.g., P-101), and technical abbreviations, "
                    f"while script phonemes require Windows Indic Speech Language Packs."
                )
            }
        return {
            "is_fully_compatible": True,
            "script": "English/Latin",
            "warning": ""
        }

    def synthesize_to_wav(self, text: str, filename: Optional[str] = None) -> Optional[Path]:
        """Synthesize text into a local WAV audio file.

        Args:
            text: Text content to speak.
            filename: Target wav file name.

        Returns:
            Optional[Path]: Absolute path to generated WAV file or None if unavailable.
        """
        if not self.is_available():
            logger.warning("Local TTS is not available on this platform.")
            return None

        clean_text = self.clean_text_for_speech(text)
        if not clean_text:
            return None

        target_name = filename or f"tts_{hash(clean_text) & 0xFFFFFFFF}.wav"
        target_path = self.output_dir / target_name

        # Escape text for PowerShell string
        safe_text = clean_text.replace("'", "''").replace('"', '`"')

        # PowerShell script to synthesize WAV file
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$synth.SetOutputToWaveFile('{str(target_path.resolve())}'); "
            f"$synth.Speak('{safe_text[:1200]}'); "
            "$synth.Dispose();"
        )

        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                capture_output=True,
                text=True,
                timeout=25
            )
            if res.returncode == 0 and target_path.exists() and target_path.stat().st_size > 44:
                logger.info(f"Synthesized local speech audio: {target_path} ({target_path.stat().st_size} bytes)")
                return target_path
            else:
                logger.error(f"TTS synthesis failed: {res.stderr}")
                return None
        except Exception as e:
            logger.error(f"Error during local TTS generation: {e}")
            return None

    def cleanup_old_audio_files(self, max_age_hours: int = 24) -> int:
        """Safely delete cached audio files older than max_age_hours."""
        cleaned_count = 0
        now = time.time()
        cutoff = now - (max_age_hours * 3600)

        for f in self.output_dir.glob("tts_*.wav"):
            try:
                if f.stat().st_mtime < cutoff:
                    f.unlink()
                    cleaned_count += 1
            except Exception:
                pass
        return cleaned_count

    def get_engine_info(self) -> Dict[str, Any]:
        """Return engine metadata and privacy guarantee."""
        return {
            "engine": "Windows SAPI5 Offline Synthesizer" if self._sapi_available else "None",
            "is_available": self._sapi_available,
            "offline_only": True,
            "installed_voices": self._installed_voices,
            "output_directory": str(self.output_dir)
        }


# Global instance
local_tts = LocalTextToSpeech()
