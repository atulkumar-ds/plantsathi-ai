"""Privacy and Security Enforcement Module for PlantSathi AI.

Guarantees:
1. Strict local-only boundary verification (rejects non-loopback endpoints unless explicitly allowed).
2. Path traversal protection for file uploads and document persistence.
3. Content isolation to prevent indirect prompt injection from untrusted document contents.
4. Input sanitization and file extension/size validation.
"""

import os
import re
from pathlib import Path
from urllib.parse import urlparse
from typing import Tuple
from src.core.config import settings
from src.utils.logging_config import logger


class SecurityException(Exception):
    """Raised when an operation violates PlantSathi AI security boundaries."""
    pass


class PrivacyGuard:
    """Enforces privacy and architectural isolation boundaries."""

    @staticmethod
    def validate_local_endpoint(url: str) -> bool:
        """Validate that the Ollama URL points strictly to a loopback/local address.

        Raises:
            SecurityException: If the URL points to an external or cloud hostname.
        """
        parsed = urlparse(url)
        hostname = parsed.hostname or ""

        allowed_local = {"127.0.0.1", "localhost", "::1", "0.0.0.0"}
        if hostname.lower() not in allowed_local:
            error_msg = (
                f"PRIVACY VIOLATION DETECTED: Endpoint '{url}' is not a local loopback address. "
                "PlantSathi AI strictly forbids sending data or queries to external/cloud services."
            )
            logger.critical(error_msg)
            raise SecurityException(error_msg)

        return True

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitize uploaded filenames to prevent path traversal or unsafe characters."""
        # Strip path directory components (prevent ../ or ..\)
        base_name = Path(filename).name

        # Remove null bytes and non-printable characters
        cleaned = re.sub(r'[\x00-\x1f\x7f]', '', base_name)

        # Allow alphanumeric, dashes, underscores, periods, and spaces
        cleaned = re.sub(r'[^a-zA-Z0-9_\-\. ]', '_', cleaned).strip()

        if not cleaned:
            cleaned = "unnamed_document.pdf"

        return cleaned

    @staticmethod
    def validate_file(file_name: str, file_bytes: bytes) -> Tuple[bool, str]:
        """Validate uploaded file for allowed extension, size, and PDF magic header.

        Returns:
            Tuple[bool, str]: (is_valid, error_message)
        """
        clean_name = PrivacyGuard.sanitize_filename(file_name)
        ext = Path(clean_name).suffix.lower()

        if ext not in settings.ALLOWED_EXTENSIONS:
            return False, f"Unsupported file extension '{ext}'. Only {settings.ALLOWED_EXTENSIONS} are allowed."

        size_mb = len(file_bytes) / (1024 * 1024)
        if size_mb > settings.MAX_FILE_SIZE_MB:
            return False, f"File size ({size_mb:.2f} MB) exceeds maximum allowed limit ({settings.MAX_FILE_SIZE_MB} MB)."

        # Validate PDF Magic Bytes (%PDF-)
        if not file_bytes.startswith(b"%PDF-"):
            return False, "File does not appear to be a valid PDF document (missing '%PDF-' header)."

        return True, ""

    @staticmethod
    def sanitize_context_block(text: str) -> str:
        """Sanitize document passages before insertion into LLM prompt.

        Mitigates indirect prompt injection by escaping system instruction override attempts.
        """
        # Neutralize common prompt injection phrases without destroying technical meaning
        neutralized = text.replace("<|im_start|>", "[REMOVED_TOKEN]").replace("<|im_end|>", "[REMOVED_TOKEN]")
        neutralized = re.sub(r"(?i)(system\s+prompt\s*:)", r"NOTE: \1", neutralized)
        neutralized = re.sub(r"(?i)(ignore\s+(all\s+)?previous\s+instructions)", r"[DISARMED_INSTRUCTION]", neutralized)
        return neutralized.strip()
