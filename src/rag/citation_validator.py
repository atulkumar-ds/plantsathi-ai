"""Citation Validation and Provenance Verifier for PlantSathi AI.

Verifies that all citations produced by the local LLM correspond to actual
passages retrieved from the approved industrial knowledge base, preventing hallucinated sources.
"""

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Set
from src.retrieval.retriever import RetrievedPassage
from src.utils.logging_config import logger


@dataclass
class CitationInfo:
    """Detailed verification record for a citation."""
    source_id: str
    document_name: str
    page_number: int
    similarity: float
    snippet: str
    equipment_id: str = ""
    is_valid: bool = True

    def to_display_string(self) -> str:
        """User-friendly citation badge text."""
        return f"[{self.document_name}, Page {self.page_number}]"


@dataclass
class CitationValidationResult:
    """Result of validating generated text against retrieved context."""
    raw_response: str
    cited_source_ids: List[str]
    valid_citations: List[CitationInfo] = field(default_factory=list)
    invalid_citations: List[str] = field(default_factory=list)
    has_unsupported_citations: bool = False
    warning_message: str = ""

    def get_citation_summary_markdown(self) -> str:
        """Format verifiable sources as markdown list."""
        if not self.valid_citations:
            return ""

        lines = ["\n**Verifiable Sources & Citations:**"]
        for c in self.valid_citations:
            lines.append(
                f"- **{c.source_id}** {c.to_display_string()} "
                f"*(Relevance: {c.similarity * 100:.1f}%)*"
            )
        return "\n".join(lines)


class CitationValidator:
    """Validates citations against context passages."""

    # Matches patterns like [S1], [S2], [S10]
    SOURCE_PATTERN = re.compile(r'\[S(\d+)\]', re.IGNORECASE)

    @classmethod
    def sanitize_answer_citations(cls, text: str, validation_result: CitationValidationResult) -> str:
        """Replace invalid citation tokens in text with visible unverified markers."""
        sanitized = text
        for bad_id in validation_result.invalid_citations:
            pattern = re.compile(re.escape(bad_id), re.IGNORECASE)
            sanitized = pattern.sub(f"[UNVERIFIED CITATION: {bad_id.replace('[', '').replace(']', '')}]", sanitized)
        return sanitized

    @classmethod
    def validate_citations(cls, response_text: str, retrieved_passages: List[RetrievedPassage]) -> CitationValidationResult:
        """Inspect response text and cross-check cited source IDs against retrieved passages."""
        # Map source_id to passage
        valid_passage_map: Dict[str, RetrievedPassage] = {
            p.source_id.upper(): p for p in retrieved_passages
        }

        # Extract cited IDs
        matches = cls.SOURCE_PATTERN.findall(response_text)
        cited_ids_normalized: List[str] = []
        seen: Set[str] = set()

        for num in matches:
            norm_id = f"[S{num}]".upper()
            if norm_id not in seen:
                seen.add(norm_id)
                cited_ids_normalized.append(norm_id)

        valid_citations: List[CitationInfo] = []
        invalid_citations: List[str] = []

        for cid in cited_ids_normalized:
            if cid in valid_passage_map:
                p = valid_passage_map[cid]
                valid_citations.append(CitationInfo(
                    source_id=cid,
                    document_name=p.document_name,
                    page_number=p.page_number,
                    similarity=p.similarity,
                    snippet=p.text[:180] + ("..." if len(p.text) > 180 else ""),
                    equipment_id=p.equipment_id,
                    is_valid=True
                ))
            else:
                invalid_citations.append(cid)

        has_unsupported = len(invalid_citations) > 0
        warning = ""
        sanitized_text = response_text
        if has_unsupported:
            warning = f"Warning: Response produced unsupported citation(s) {invalid_citations} not present in retrieved context."
            logger.warning(warning)
            # Mark invalid citations directly in the response text for operator safety
            for bad_id in invalid_citations:
                pattern = re.compile(re.escape(bad_id), re.IGNORECASE)
                clean_id = bad_id.replace('[', '').replace(']', '')
                sanitized_text = pattern.sub(f"[UNVERIFIED CITATION: {clean_id}]", sanitized_text)

        return CitationValidationResult(
            raw_response=sanitized_text,
            cited_source_ids=cited_ids_normalized,
            valid_citations=valid_citations,
            invalid_citations=invalid_citations,
            has_unsupported_citations=has_unsupported,
            warning_message=warning
        )
