"""End-to-End Real Voice Copilot Verification Script.

Tests the full lifecycle:
1. Audio generation / capture (WAV audio with spoken query).
2. Local transcription using faster-whisper (STT).
3. Query inspection and transmission to Grounded RAG.
4. Passage retrieval from ChromaDB (BGE-M3) and LLM generation (Qwen3).
5. Source citation validation and page matching.
6. Local speech synthesis of the answer (TTS).
7. Out-of-domain query refusal testing.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.voice.text_to_speech import local_tts
from src.voice.speech_to_text import local_stt
from src.voice.voice_copilot import voice_copilot

def run_verification():
    print("==================================================")
    print("1. GENERATING & TRANSCRIBING OPERATOR AUDIO QUERY")
    print("==================================================")
    test_q = "What lubricant oil is required for pump P-101 and what is the sump capacity?"
    q_wav = local_tts.synthesize_to_wav(test_q, filename="test_operator_query.wav")
    assert q_wav and q_wav.exists()
    print(f"Generated test query audio: {q_wav.name} ({q_wav.stat().st_size} bytes)")

    # Transcribe via faster-whisper
    trans_res = voice_copilot.transcribe_audio(q_wav, language="en")
    print(f"Transcribed Query: \"{trans_res.text}\"")
    print(f"Detected Language: {trans_res.language} (Confidence: {trans_res.language_probability:.2f})")
    print(f"STT Duration: {trans_res.duration_seconds:.2f}s | Engine: {trans_res.engine} ({trans_res.model_size})")

    assert trans_res.is_success, f"Transcription failed: {trans_res.error_message}"
    assert "lubricant" in trans_res.text.lower() or "p101" in trans_res.text.lower() or "p-101" in trans_res.text.lower() or "oil" in trans_res.text.lower()

    print("\n==================================================")
    print("2. SUBMITTING TO GROUNDED RAG (BGE-M3 + QWEN3)")
    print("==================================================")
    rag_res = voice_copilot.generate_rag_answer(trans_res.text, language="en")
    print(f"RAG Response Answer:\n{rag_res.answer}\n")
    print(f"Evidence Grounded: {rag_res.has_evidence}")
    print(f"Verified Citations:")
    for c in rag_res.citations:
        print(f" - [{c.source_id}] {c.document_name} Page {c.page_number} (Match: {c.similarity*100:.1f}%)")

    assert rag_res.has_evidence is True, "Expected evidence from indexed Pump P-101 manual"
    assert len(rag_res.citations) > 0, "Expected at least one verified citation"
    assert any(c.page_number in (2, 3) for c in rag_res.citations), "Expected citation pointing to Page 2 or 3"

    print("\n==================================================")
    print("3. SYNTHESIZING SPOKEN ANSWER LOCALLY (SAPI5 TTS)")
    print("==================================================")
    ans_wav, compat = voice_copilot.synthesize_answer_speech(rag_res.answer, filename="test_operator_answer.wav")
    assert ans_wav and ans_wav.exists()
    print(f"Synthesized Spoken Answer Audio: {ans_wav.name} ({ans_wav.stat().st_size} bytes)")
    print(f"TTS Engine Compatibility: {compat['script']} (Fully Compatible: {compat['is_fully_compatible']})")

    print("\n==================================================")
    print("4. TESTING OUT-OF-DOMAIN REFUSAL")
    print("==================================================")
    unsupp_q = "What is the quantum encryption frequency of reactor vessel RV-999?"
    unsupp_res = voice_copilot.generate_rag_answer(unsupp_q, language="en")
    print(f"Refusal Response Answer:\n{unsupp_res.answer}")
    print(f"Has Evidence: {unsupp_res.has_evidence}")
    assert not unsupp_res.has_evidence or "not available" in unsupp_res.answer.lower() or "knowledge base" in unsupp_res.answer.lower()
    print("Out-of-domain safe abstention verified!")

    print("\n==================================================")
    print("5. TESTING WAV UPLOAD FALLBACK AS BYTES")
    print("==================================================")
    with open(q_wav, "rb") as f:
        audio_bytes = f.read()
    byte_trans_res = voice_copilot.transcribe_audio(audio_bytes, filename="uploaded_inquiry.wav", language="en")
    assert byte_trans_res.is_success
    print(f"Byte Ingestion Transcription: \"{byte_trans_res.text[:60]}...\"")

    print("\n==================================================")
    print("✅ ALL 5 REAL END-TO-END SCENARIOS VERIFIED!")
    print("==================================================")

if __name__ == "__main__":
    run_verification()
