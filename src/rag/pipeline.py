"""End-to-End Grounded RAG Pipeline for PlantSathi AI.

Orchestrates input validation, semantic retrieval, context formation,
local LLM generation (Qwen3), citation verification, and query telemetry.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from src.core.config import settings
from src.core.ollama_client import ollama_client
from src.database.metadata_store import MetadataStore
from src.rag.citation_validator import CitationValidator, CitationInfo, CitationValidationResult
from src.rag.prompts import SYSTEM_PROMPT, build_rag_prompt
from src.retrieval.retriever import Retriever, RetrievedPassage
from src.retrieval.vector_store import vector_store
from src.utils.logging_config import logger


@dataclass
class RAGResponse:
    """Complete structured response from the industrial RAG pipeline."""
    question: str
    answer: str
    passages: List[RetrievedPassage] = field(default_factory=list)
    citations: List[CitationInfo] = field(default_factory=list)
    invalid_citations: List[str] = field(default_factory=list)
    latency_ms: float = 0.0
    language: str = "en"
    has_evidence: bool = True
    warning_message: str = ""

    def get_full_response_text(self) -> str:
        """Combine answer text with validated citations footnote."""
        if not self.has_evidence:
            return self.answer

        footnote_lines = []
        if self.citations:
            footnote_lines.append("\n\n---\n**Verified Source References:**")
            for c in self.citations:
                footnote_lines.append(f"- **{c.source_id}** [{c.document_name}, Page {c.page_number}]")

        if self.invalid_citations:
            footnote_lines.append(f"\n*(Note: Model cited unverified references: {self.invalid_citations})*")

        return self.answer + "\n".join(footnote_lines)


class RAGPipeline:
    """Industrial knowledge question-answering pipeline."""

    def __init__(
        self,
        retriever_inst: Optional[Retriever] = None,
        metadata_db: Optional[MetadataStore] = None
    ):
        self.retriever = retriever_inst or Retriever()
        self.metadata_store = metadata_db or MetadataStore()
        self.client = ollama_client

    def answer_question(
        self,
        question: str,
        language: str = "en",
        top_k: Optional[int] = None,
        filter_metadata: Optional[Dict[str, Any]] = None,
        temperature: Optional[float] = None
    ) -> RAGResponse:
        """Process user question through grounded RAG workflow.

        Args:
            question: Industrial inquiry.
            language: Target response language ('en', 'hi', 'te').
            top_k: Number of passages to retrieve.
            filter_metadata: Optional filter dict.
            temperature: Sampling temperature for generation.

        Returns:
            RAGResponse object.
        """
        start_time = time.perf_counter()
        cleaned_question = question.strip()

        if not cleaned_question:
            return RAGResponse(
                question=question,
                answer="Please enter a valid question regarding equipment, maintenance, or procedures.",
                has_evidence=False
            )

        # 1. Check if knowledge base is empty
        if vector_store.count() == 0:
            return RAGResponse(
                question=cleaned_question,
                answer=(
                    "No industrial documents have been indexed yet in PlantSathi AI.\n\n"
                    "Please navigate to **Document Management** to upload equipment manuals, SOPs, or safety records."
                ),
                has_evidence=False
            )

        # 2. Semantic retrieval
        passages = self.retriever.retrieve(
            query=cleaned_question,
            top_k=top_k,
            filter_metadata=filter_metadata
        )

        # 3. Insufficient evidence handling (refusal without LLM call if no passages)
        if not passages:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            abstention_answer = (
                "The requested information is not available in the indexed industrial knowledge base. "
                "No relevant procedures, equipment manuals, or specifications were retrieved for this query."
            )
            self.metadata_store.log_query(
                question=cleaned_question,
                language=language,
                chunks_count=0,
                citations_count=0,
                response_time_ms=elapsed_ms
            )
            return RAGResponse(
                question=cleaned_question,
                answer=abstention_answer,
                passages=[],
                citations=[],
                latency_ms=round(elapsed_ms, 2),
                language=language,
                has_evidence=False
            )

        # 4. Construct grounded prompt
        prompt = build_rag_prompt(
            question=cleaned_question,
            passages=passages,
            language=language
        )

        # 5. Generate answer using local Qwen3
        raw_answer = self.client.generate_answer(
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT,
            temperature=temperature
        )

        # 6. Validate citations
        val_result: CitationValidationResult = CitationValidator.validate_citations(
            response_text=raw_answer,
            retrieved_passages=passages
        )

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0

        # 7. Record query telemetry
        self.metadata_store.log_query(
            question=cleaned_question,
            language=language,
            chunks_count=len(passages),
            citations_count=len(val_result.valid_citations),
            response_time_ms=elapsed_ms
        )

        logger.info(
            f"Answered query in {elapsed_ms:.1f}ms with {len(val_result.valid_citations)} valid citations."
        )

        return RAGResponse(
            question=cleaned_question,
            answer=val_result.raw_response,
            passages=passages,
            citations=val_result.valid_citations,
            invalid_citations=val_result.invalid_citations,
            latency_ms=round(elapsed_ms, 2),
            language=language,
            has_evidence=True,
            warning_message=val_result.warning_message
        )


# Global instance
rag_pipeline = RAGPipeline()
