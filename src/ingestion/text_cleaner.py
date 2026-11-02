"""Text cleaning and normalization utility for PlantSathi AI.

Preserves multilingual Unicode characters (Hindi, Telugu, etc.),
normalizes inconsistent whitespace, and removes unprintable artifacts.
"""

import re
import unicodedata


class TextCleaner:
    """Cleans and standardizes extracted text while protecting multilingual scripts."""

    @staticmethod
    def clean_text(text: str) -> str:
        """Clean raw text extracted from PDFs.

        - Preserves Indic Unicode scripts (Devanagari, Telugu).
        - Strips null bytes and unusual control characters.
        - Collapses excessive blank lines and spaces while preserving paragraph breaks.
        """
        if not text:
            return ""

        # Normalize Unicode to NFC form (canonical decomposition followed by canonical composition)
        normalized = unicodedata.normalize("NFC", text)

        # Remove control characters except standard whitespace (\n, \r, \t)
        cleaned = "".join(ch for ch in normalized if ch in "\n\r\t" or unicodedata.category(ch)[0] != "C")

        # Normalize line endings to \n
        cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")

        # Replace excessive spaces/tabs on each line with a single space
        lines = [re.sub(r'[ \t]+', ' ', line).strip() for line in cleaned.split("\n")]

        # Collapse more than 2 consecutive newlines into 2 (preserving paragraph spacing)
        result = []
        consecutive_blank = 0
        for line in lines:
            if not line:
                consecutive_blank += 1
                if consecutive_blank <= 1:
                    result.append("")
            else:
                consecutive_blank = 0
                result.append(line)

        return "\n".join(result).strip()
