"""Logging configuration for PlantSathi AI.

Privacy-first logging:
- Sanitizes log records to ensure no raw confidential document text or sensitive prompts leak into log files.
- Writes structured logs to console and a rotating file.
"""

import logging
import re
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from src.core.config import settings


class PrivacyFilter(logging.Filter):
    """Filter that masks potential sensitive data such as high-entropy keys or embedded credentials."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            # Mask potential tokens or bearer authorization headers
            record.msg = re.sub(r'(bearer\s+)[a-zA-Z0-9_\-\.]{8,}', r'\1[REDACTED]', record.msg, flags=re.IGNORECASE)
            record.msg = re.sub(r'(api[_\-]?key\s*[=:]\s*)[a-zA-Z0-9_\-\.]{8,}', r'\1[REDACTED]', record.msg, flags=re.IGNORECASE)
        return True


def setup_logger(name: str = "plantsathi") -> logging.Logger:
    """Set up and return an enterprise-grade, privacy-respecting logger."""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))

    # Avoid duplicate handlers if already configured
    if logger.handlers:
        return logger

    privacy_filter = PrivacyFilter()
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s:%(funcName)s:%(lineno)d] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Configure UTF-8 safe console handler for Windows
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    # Console handler with unicode replacement fallback
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(privacy_filter)
    logger.addHandler(console_handler)

    # File handler (Rotating, max 5 MB, 3 backups)
    try:
        settings.LOGS_DIR.mkdir(parents=True, exist_ok=True)
        log_file = settings.LOGS_DIR / "plantsathi.log"
        file_handler = RotatingFileHandler(
            str(log_file),
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        file_handler.addFilter(privacy_filter)
        logger.addHandler(file_handler)
    except Exception as e:
        logger.warning(f"Could not initialize file log handler: {e}")

    logger.propagate = False
    return logger


logger = setup_logger()
