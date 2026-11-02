"""Industrial RAG Prompts and Grounding Directives for PlantSathi AI.

Designed to prevent hallucination, enforce source citations, and support
multilingual responses (English, Hindi, Telugu).
"""

from typing import List
from src.retrieval.retriever import RetrievedPassage

SYSTEM_PROMPT = """You are PlantSathi AI, an industrial knowledge assistant and factory decision-support system.
Your mission is to provide accurate, strictly grounded guidance to industrial engineers, technicians, and operators.

CORE GROUNDING RULES:
1. Answer questions USING ONLY the supplied approved document passages provided below.
2. DO NOT invent industrial procedures, technical specifications, error-code meanings, maintenance actions, or safety instructions.
3. For EVERY factual claim based on the documents, you MUST cite the supporting source identifier (for example: [S1], [S2]).
4. If the supplied documents do not contain enough evidence to answer the question, clearly state: "The requested information is not available in the indexed industrial knowledge base." Do NOT guess or extrapolate.
5. If multiple documents conflict, explain the conflict clearly and identify the differing document sources and versions.
6. SAFETY FIRST:
   - NEVER replace or override a factory-approved Standard Operating Procedure (SOP).
   - NEVER advise workers to bypass safety interlocks, emergency stops, personal protective equipment (PPE), or authorized lockout/tagout (LOTO) protocols.
   - For potentially hazardous issues, explicitly direct workers to the approved procedure and their qualified supervisor.
7. LANGUAGE INSTRUCTIONS:
   - If the user asks in Hindi or the requested language is Hindi, reply in clear, professional Hindi (हिन्दी) using Devanagari script.
   - If the user asks in Telugu or the requested language is Telugu, reply in clear, professional Telugu (తెలుగు) script.
   - Otherwise, reply in English.
   - Always retain technical codes, part numbers, and source citations (like [S1]) exactly as written regardless of language.
"""


def build_rag_prompt(question: str, passages: List[RetrievedPassage], language: str = "en") -> str:
    """Format prompt with retrieved context passages and source identifiers."""
    context_blocks = []
    for passage in passages:
        context_blocks.append(
            f"--- SOURCE {passage.source_id} ---\n"
            f"Document: {passage.document_name} | Page: {passage.page_number} | "
            f"Equipment: {passage.equipment_id or 'General'} | Version: {passage.version}\n"
            f"Content:\n{passage.text}\n"
        )

    context_str = "\n".join(context_blocks)

    lang_instruction = ""
    if language.lower() in ("hi", "hindi"):
        lang_instruction = "\nIMPORTANT: Please generate the final response in clear Hindi (हिन्दी) while keeping source citations like [S1] intact."
    elif language.lower() in ("te", "telugu"):
        lang_instruction = "\nIMPORTANT: Please generate the final response in clear Telugu (తెలుగు) while keeping source citations like [S1] intact."

    user_prompt = f"""APPROVED INDUSTRIAL DOCUMENT PASSAGES:
{context_str}
----------------------------------------------------
USER QUESTION:
{question}
{lang_instruction}

Provide your grounded answer with citations ([S1], [S2], etc.):"""

    return user_prompt
