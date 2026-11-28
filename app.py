"""PlantSathi AI — Privacy-First Multilingual Industrial Knowledge Copilot.

Production-minded Streamlit application for factory decision-support,
technical manual retrieval, and verifiable procedural assistance.
"""

import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd
import streamlit as st

from src.core.config import settings
from src.core.model_manager import model_manager
from src.core.ollama_client import ollama_client
from src.database.metadata_store import MetadataStore
from src.ingestion.document_manager import document_manager
from src.rag.pipeline import rag_pipeline
from src.retrieval.retriever import retriever
from src.retrieval.vector_store import vector_store
from src.security.privacy import PrivacyGuard
from src.voice.speech_to_text import local_stt
from src.voice.text_to_speech import local_tts
from src.voice.voice_copilot import voice_copilot
from src.voice.voice_stream_server import voice_stream_server
from src.voice.component.realtime_voice_console import render_voice_console_html
import streamlit.components.v1 as components


# ==========================================
# PAGE CONFIGURATION & ENTERPRISE STYLING
# ==========================================
st.set_page_config(
    page_title="PlantSathi AI — Industrial Knowledge Copilot",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom High-Contrast Industrial Theme (Slate, Steel Blue & Mint Accent)
CUSTOM_CSS = """
<style>
    /* Global Styles */
    .stApp {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    
    /* Header & Badges */
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        letter-spacing: -0.5px;
        color: #F8FAFC !important;
        margin-bottom: 0px;
    }
    .sub-title {
        font-size: 1.0rem;
        color: #94A3B8 !important;
        margin-bottom: 1.5rem;
    }
    
    /* High-Contrast Industrial Metric Cards */
    .metric-card {
        background-color: #1E293B !important;
        border: 1px solid #334155 !important;
        border-radius: 8px;
        padding: 18px 20px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.25);
        transition: transform 0.15s ease, border-color 0.15s ease;
    }
    .metric-card:hover {
        border-color: #38BDF8 !important;
        transform: translateY(-2px);
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #38BDF8 !important;
    }
    .metric-label {
        font-size: 0.82rem;
        text-transform: uppercase;
        font-weight: 600;
        letter-spacing: 0.5px;
        color: #94A3B8 !important;
        margin-top: 4px;
    }

    /* Privacy Banner */
    .privacy-badge {
        display: inline-flex;
        align-items: center;
        background-color: #064E3B !important;
        border: 1px solid #059669 !important;
        color: #A7F3D0 !important;
        padding: 6px 12px;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-bottom: 1rem;
    }

    /* High-Contrast Citation Card (WCAG AAA Compliant) */
    .citation-card {
        background-color: #1E293B !important;
        border: 1px solid #334155 !important;
        border-left: 4px solid #38BDF8 !important;
        border-radius: 8px !important;
        padding: 12px 16px !important;
        margin-top: 10px !important;
        margin-bottom: 10px !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3) !important;
    }
    .citation-header {
        display: flex;
        align-items: center;
        gap: 10px;
        flex-wrap: wrap;
        margin-bottom: 8px;
    }
    .citation-badge {
        background-color: #0284C7 !important;
        color: #FFFFFF !important;
        font-weight: 700;
        font-size: 0.8rem;
        padding: 2px 8px;
        border-radius: 4px;
        letter-spacing: 0.5px;
    }
    .citation-doc {
        font-weight: 600;
        font-size: 0.92rem;
        color: #38BDF8 !important;
    }
    .citation-page {
        background-color: #334155 !important;
        color: #F1F5F9 !important;
        font-size: 0.8rem;
        padding: 2px 8px;
        border-radius: 4px;
        font-weight: 600;
    }
    .citation-relevance {
        margin-left: auto;
        font-size: 0.8rem;
        color: #34D399 !important;
        font-weight: 600;
    }
    .citation-snippet {
        background-color: #0F172A !important;
        color: #E2E8F0 !important;
        border-left: 3px solid #64748B !important;
        padding: 8px 12px !important;
        border-radius: 4px;
        font-size: 0.86rem !important;
        line-height: 1.45;
        margin-top: 6px;
        font-family: inherit;
    }

    /* High-Contrast Raw Passage Excerpt */
    .passage-box {
        background-color: #1E293B !important;
        border: 1px solid #334155 !important;
        border-radius: 6px !important;
        padding: 12px 16px !important;
        margin-bottom: 10px !important;
    }
    .passage-header {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 6px;
        font-size: 0.88rem;
        color: #F8FAFC !important;
    }
    .passage-content {
        background-color: #0F172A !important;
        color: #E2E8F0 !important;
        border: 1px solid #334155 !important;
        padding: 10px 14px !important;
        border-radius: 4px !important;
        font-family: Consolas, Monaco, monospace !important;
        font-size: 0.82rem !important;
        line-height: 1.4 !important;
        white-space: pre-wrap !important;
        word-break: break-word !important;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ==========================================
# SESSION STATE INITIALIZATION
# ==========================================
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "language" not in st.session_state:
    st.session_state.language = "English"
if "top_k" not in st.session_state:
    st.session_state.top_k = settings.TOP_K_RETRIEVAL
if "temperature" not in st.session_state:
    st.session_state.temperature = settings.GENERATION_TEMPERATURE
if "doc_scope" not in st.session_state:
    st.session_state.doc_scope = "All Documents"
if "enable_tts" not in st.session_state:
    st.session_state.enable_tts = False

# Voice Copilot Session State
if "voice_input_lang" not in st.session_state:
    st.session_state.voice_input_lang = "Auto-Detect (Whisper)"
if "voice_response_lang" not in st.session_state:
    st.session_state.voice_response_lang = "English"
if "voice_transcribed_text" not in st.session_state:
    st.session_state.voice_transcribed_text = ""
if "voice_confirmed_query" not in st.session_state:
    st.session_state.voice_confirmed_query = ""
if "voice_rag_response" not in st.session_state:
    st.session_state.voice_rag_response = None
if "voice_audio_path" not in st.session_state:
    st.session_state.voice_audio_path = None
if "voice_transcription_metrics" not in st.session_state:
    st.session_state.voice_transcription_metrics = None
if "voice_auto_speak" not in st.session_state:
    st.session_state.voice_auto_speak = True


# ==========================================
# SIDEBAR NAVIGATION & SYSTEM HEALTH
# ==========================================
with st.sidebar:
    st.markdown("### ⚙️ PlantSathi AI")
    st.caption("Privacy-First Industrial Copilot")
    st.markdown('<div class="privacy-badge">🔒 100% Air-Gapped Local AI</div>', unsafe_allow_html=True)

    nav_choice = st.radio(
        "Navigation",
        [
            "📊 Dashboard",
            "💬 Ask PlantSathi",
            "📚 Knowledge Base",
            "📥 Document Management",
            "🎙️ Voice Copilot",
            "🖥️ System Status",
            "⚙️ Settings",
            "ℹ️ About"
        ],
        index=0
    )

    st.markdown("---")
    st.markdown("#### Hardware & Models")
    health = model_manager.get_system_health()
    
    col_ind1, col_lbl1 = st.columns([1, 4])
    with col_ind1:
        st.write("🟢" if health["ollama_connected"] else "🔴")
    with col_lbl1:
        st.caption(f"Ollama: {'Online' if health['ollama_connected'] else 'Offline'}")

    col_ind2, col_lbl2 = st.columns([1, 4])
    with col_ind2:
        st.write("🟢" if health["llm_available"] else "🔴")
    with col_lbl2:
        st.caption(f"LLM: {settings.LLM_MODEL}")

    col_ind3, col_lbl3 = st.columns([1, 4])
    with col_ind3:
        st.write("🟢" if health["embedding_available"] else "🔴")
    with col_lbl3:
        st.caption(f"Embed: {settings.EMBEDDING_MODEL}")

    st.markdown("---")
    st.markdown("#### Voice Modules")
    stt_info = local_stt.get_engine_info()
    tts_info = local_tts.get_engine_info()
    st.caption(f"{'🟢' if tts_info['is_available'] else '🔴'} TTS: {tts_info['engine']}")
    st.caption(f"{'🟢' if stt_info['is_available'] else '🟡'} STT: {stt_info['engine']} ({stt_info['model_size']})")

    st.markdown("---")
    st.caption("v1.0.0-production | NVIDIA RTX 3050 (4GB)")


# ==========================================
# PAGE 1: DASHBOARD
# ==========================================
if nav_choice == "📊 Dashboard":
    st.markdown('<div class="main-title">PlantSathi AI Industrial Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Real-time status of local knowledge vectors, processed manuals, and operator queries.</div>', unsafe_allow_html=True)

    stats = document_manager.metadata_store.get_dashboard_stats()
    
    # KPI Grid
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{stats['total_documents']}</div>
            <div class="metric-label">Indexed Documents</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{stats['total_pages']}</div>
            <div class="metric-label">Processed Pages</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{stats['total_chunks']}</div>
            <div class="metric-label">Knowledge Vectors</div>
        </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{stats['total_queries']}</div>
            <div class="metric-label">Operator Queries</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Activity & Health Columns
    c_left, c_right = st.columns([2, 1])
    with c_left:
        st.subheader("Recent Document Ingestions")
        recent = stats.get("recent_documents", [])
        if recent:
            df_recent = pd.DataFrame(recent)[[
                "document_name", "document_type", "equipment_id", "total_pages", "total_chunks", "status"
            ]]
            df_recent.columns = ["Document", "Type", "Equipment", "Pages", "Chunks", "Status"]
            st.dataframe(df_recent, use_container_width=True, hide_index=True)
        else:
            st.info("No documents indexed yet. Head over to **Document Management** to upload equipment manuals or SOPs.")

    with c_right:
        st.subheader("System Infrastructure")
        st.markdown(f"""
        - **Inference Runtime:** Local Ollama Daemon (`{settings.OLLAMA_BASE_URL}`)
        - **Generative LLM:** `{settings.LLM_MODEL}`
        - **Vector Dimensions:** 1,024 (BGE-M3 Dense)
        - **Vector Database:** ChromaDB HNSW Persistence (`{vector_store.count()}` active vectors)
        - **Average Response Latency:** `{stats['avg_response_time_ms']} ms`
        - **OCR Detection Flagged:** `{stats['total_ocr_needed']} pages`
        """)


# ==========================================
# PAGE 2: ASK PLANTSATHI (RAG CHAT)
# ==========================================
elif nav_choice == "💬 Ask PlantSathi":
    st.markdown('<div class="main-title">Ask PlantSathi AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Grounded plant decision-support with verifiable citations. Zero hallucination tolerance.</div>', unsafe_allow_html=True)

    # Fetch available indexed documents for scoping
    all_docs = document_manager.list_documents()
    doc_options = ["All Documents"] + [d["document_name"] for d in all_docs]

    # Control bar
    bar_col1, bar_col2, bar_col3, bar_col4 = st.columns([2, 2, 2, 1.5])
    with bar_col1:
        lang_sel = st.selectbox(
            "Response Language",
            ["English", "Hindi (हिन्दी)", "Telugu (తెలుగు)"],
            index=0 if st.session_state.language == "English" else (1 if "Hindi" in st.session_state.language else 2)
        )
        st.session_state.language = lang_sel
    with bar_col2:
        scope_sel = st.selectbox(
            "Document Scope",
            doc_options,
            index=0 if st.session_state.doc_scope not in doc_options else doc_options.index(st.session_state.doc_scope)
        )
        st.session_state.doc_scope = scope_sel
    with bar_col3:
        k_val = st.slider("Retrieval Depth (Top-K)", min_value=1, max_value=8, value=st.session_state.top_k)
        st.session_state.top_k = k_val
    with bar_col4:
        st.write("")
        st.write("")
        if st.button("🧹 Clear Chat", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()

    # Voice readout toggle
    st.session_state.enable_tts = st.checkbox("🔊 Speak Answer Aloud (Local SAPI5 Audio)", value=st.session_state.enable_tts)

    st.markdown("---")

    # Example question pill buttons across both manuals
    st.caption("Quick Inquiries across Indexed Technical Manuals:")
    col_q1, col_q2, col_q3, col_q4 = st.columns(4)
    preset_q = None
    if col_q1.button("🔧 Pump P-101 Lubricant?"):
        preset_q = "What type of lubricant oil should be used in the pump bearing and what is the sump capacity?"
    if col_q2.button("⚠️ Fault Code E-101?"):
        preset_q = "How do I diagnose and fix excessive bearing temperature fault code E-101?"
    if col_q3.button("🛑 LOTO Isolation Sequence?"):
        preset_q = "What is the mandatory Lockout/Tagout (LOTO) isolation sequence before maintenance?"
    if col_q4.button("💻 What is a Binary Search Tree?"):
        preset_q = "What is a binary search tree (BST) and how is search performed?"

    # Display Conversation History
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("audio_path") and Path(msg["audio_path"]).exists():
                st.audio(str(msg["audio_path"]), format="audio/wav")
            if msg.get("citations"):
                st.markdown("##### 📌 Verifiable Source Citations:")
                for cit in msg["citations"]:
                    st.markdown(
                        f"""<div class="citation-card">
                            <div class="citation-header">
                                <span class="citation-badge">{cit['source_id']}</span>
                                <span class="citation-doc">{cit['document_name']}</span>
                                <span class="citation-page">Page {cit['page_number']}</span>
                                <span class="citation-relevance">{cit['similarity']*100:.1f}% Match</span>
                            </div>
                            <div class="citation-snippet">{cit['snippet']}</div>
                        </div>""",
                        unsafe_allow_html=True
                    )
            if msg.get("passages"):
                with st.expander(f"🔍 Inspect {len(msg['passages'])} Retrieved Raw Passages"):
                    for p in msg["passages"]:
                        st.markdown(
                            f"""<div class="passage-box">
                                <div class="passage-header">
                                    <strong>{p.source_id}</strong> &bull; <span style="color:#38BDF8;">{p.document_name}</span> &bull; Page {p.page_number}
                                    <span style="margin-left:auto; color:#34D399; font-weight:600;">Sim: {p.similarity:.3f}</span>
                                </div>
                                <div class="passage-content">{p.text}</div>
                            </div>""",
                            unsafe_allow_html=True
                        )

    # Chat Input
    user_input = st.chat_input("Ask an operational, maintenance, or procedural question...")
    effective_query = preset_q or user_input

    if effective_query:
        # Display user message
        st.session_state.chat_history.append({"role": "user", "content": effective_query})
        with st.chat_message("user"):
            st.markdown(effective_query)

        # Map language code
        lang_code = "en"
        if "Hindi" in st.session_state.language:
            lang_code = "hi"
        elif "Telugu" in st.session_state.language:
            lang_code = "te"

        # Apply Document Scope filter if chosen
        filter_meta: Optional[Dict[str, Any]] = None
        if st.session_state.doc_scope != "All Documents":
            filter_meta = {"document_name": st.session_state.doc_scope}

        # Generate RAG response
        with st.chat_message("assistant"):
            with st.spinner("Retrieving verified passages and generating grounded answer..."):
                resp = rag_pipeline.answer_question(
                    question=effective_query,
                    language=lang_code,
                    top_k=st.session_state.top_k,
                    filter_metadata=filter_meta,
                    temperature=st.session_state.temperature
                )

                st.markdown(resp.answer)

                # Local speech synthesis if enabled
                audio_path_str = None
                if st.session_state.enable_tts and resp.has_evidence and local_tts.is_available():
                    try:
                        wav_path = local_tts.synthesize_to_wav(resp.answer)
                        if wav_path and wav_path.exists():
                            audio_path_str = str(wav_path)
                            st.audio(str(wav_path), format="audio/wav")
                    except Exception as e:
                        st.caption(f"Speech synthesis note: {e}")

                citations_data = [
                    {
                        "source_id": c.source_id,
                        "document_name": c.document_name,
                        "page_number": c.page_number,
                        "similarity": c.similarity,
                        "snippet": c.snippet
                    }
                    for c in resp.citations
                ]

                if citations_data:
                    st.markdown("##### 📌 Verifiable Source Citations:")
                    for cit in citations_data:
                        st.markdown(
                            f"""<div class="citation-card">
                                <div class="citation-header">
                                    <span class="citation-badge">{cit['source_id']}</span>
                                    <span class="citation-doc">{cit['document_name']}</span>
                                    <span class="citation-page">Page {cit['page_number']}</span>
                                    <span class="citation-relevance">{cit['similarity']*100:.1f}% Match</span>
                                </div>
                                <div class="citation-snippet">{cit['snippet']}</div>
                            </div>""",
                            unsafe_allow_html=True
                        )

                if resp.passages:
                    with st.expander(f"🔍 Inspect {len(resp.passages)} Retrieved Raw Passages"):
                        for p in resp.passages:
                            st.markdown(
                                f"""<div class="passage-box">
                                    <div class="passage-header">
                                        <strong>{p.source_id}</strong> &bull; <span style="color:#38BDF8;">{p.document_name}</span> &bull; Page {p.page_number}
                                        <span style="margin-left:auto; color:#34D399; font-weight:600;">Sim: {p.similarity:.3f}</span>
                                    </div>
                                    <div class="passage-content">{p.text}</div>
                                </div>""",
                                unsafe_allow_html=True
                            )

                st.caption(f"⚡ Latency: {resp.latency_ms:.1f}ms | Local Model: {settings.LLM_MODEL} | Scope: {st.session_state.doc_scope}")

        st.session_state.chat_history.append({
            "role": "assistant",
            "content": resp.answer,
            "citations": citations_data,
            "passages": resp.passages,
            "audio_path": audio_path_str
        })


# ==========================================
# PAGE 3: KNOWLEDGE BASE
# ==========================================
elif nav_choice == "📚 Knowledge Base":
    st.markdown('<div class="main-title">Industrial Knowledge Base</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Inventory of verified factory documents, equipment manuals, and standard operating procedures.</div>', unsafe_allow_html=True)

    docs = document_manager.list_documents()

    if not docs:
        st.info("No documents found in knowledge base. Upload your first PDF in **Document Management**.")
    else:
        # Search & Filter
        filter_text = st.text_input("🔍 Filter documents by name, equipment ID, or department:", "")
        filtered = [
            d for d in docs
            if filter_text.lower() in d["document_name"].lower()
            or filter_text.lower() in (d["equipment_id"] or "").lower()
            or filter_text.lower() in (d["department"] or "").lower()
        ] if filter_text else docs

        st.write(f"Showing **{len(filtered)}** indexed document(s):")

        for doc in filtered:
            with st.expander(f"📄 {doc['document_name']} ({doc['equipment_id'] or 'General'}) — {doc['total_pages']} Pages | {doc['total_chunks']} Chunks"):
                col_d1, col_d2, col_d3 = st.columns(3)
                with col_d1:
                    st.write(f"**Document ID:** `{doc['document_id']}`")
                    st.write(f"**Category:** {doc['document_type']}")
                    st.write(f"**Department:** {doc['department'] or 'Unassigned'}")
                with col_d2:
                    st.write(f"**Pages with Text:** {doc['pages_with_text']} / {doc['total_pages']}")
                    st.write(f"**OCR Required Pages:** {doc['pages_needing_ocr']}")
                    st.write(f"**File Size:** {doc['file_size_bytes'] / 1024:.1f} KB")
                with col_d3:
                    st.write(f"**Version:** {doc['version']}")
                    st.write(f"**Indexed On:** {doc['created_at'][:19]}")
                    st.write(f"**Status:** `{doc['status']}`")

                st.write(f"**SHA-256 Hash:** `{doc['content_hash']}`")

                c_del, _ = st.columns([1, 4])
                with c_del:
                    if st.button(f"🗑️ Delete Document", key=f"del_{doc['document_id']}"):
                        success = document_manager.delete_document(doc["document_id"])
                        if success:
                            st.success(f"Document {doc['document_name']} deleted successfully.")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error("Failed to delete document.")


# ==========================================
# PAGE 4: DOCUMENT MANAGEMENT
# ==========================================
elif nav_choice == "📥 Document Management":
    st.markdown('<div class="main-title">Document Ingestion & Processing</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Safely upload, parse, chunk, and index industrial PDFs into local ChromaDB storage.</div>', unsafe_allow_html=True)

    # Ingestion Form
    with st.form("upload_pdf_form", clear_on_submit=False):
        uploaded_files = st.file_uploader(
            "Select Industrial PDF Document(s):",
            type=["pdf"],
            accept_multiple_files=True,
            help="Supports equipment manuals, SOPs, inspection records, and incident reports. Up to 50 MB per file."
        )

        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
        with col_m1:
            doc_type = st.selectbox("Document Category", ["Manual", "SOP", "Safety Standard", "Inspection Record", "Incident Report"])
        with col_m2:
            eq_id = st.text_input("Equipment Tag (e.g. P-101, BL-204, S-101)", "")
        with col_m3:
            dept = st.text_input("Department / Unit", "")
        with col_m4:
            ver = st.text_input("Revision Version", "1.0")

        force_reindex = st.checkbox("Force Reindexing (Replace existing vectors if duplicate)", value=False)
        submit_btn = st.form_submit_button("🚀 Start Secure Ingestion & Indexing")

    if submit_btn:
        if not uploaded_files:
            st.warning("Please select at least one PDF file to upload.")
        else:
            for file in uploaded_files:
                st.markdown(f"#### Processing `{file.name}`...")
                with st.spinner("Extracting pages, generating BGE-M3 embeddings, and indexing..."):
                    try:
                        file_bytes = file.read()
                        summary = document_manager.ingest_pdf(
                            file_source=file_bytes,
                            filename=file.name,
                            document_type=doc_type,
                            equipment_id=eq_id,
                            department=dept,
                            version=ver,
                            force_reindex=force_reindex
                        )

                        if summary.is_duplicate and not force_reindex:
                            st.warning(f"⚠️ {summary.message}")
                        else:
                            st.success(f"✅ Ingestion Complete for **{summary.document_name}**!")
                            s_col1, s_col2, s_col3, s_col4 = st.columns(4)
                            s_col1.metric("Total Pages", summary.total_pages)
                            s_col2.metric("Text Pages", summary.pages_with_text)
                            s_col3.metric("OCR Needed", summary.pages_needing_ocr)
                            s_col4.metric("Indexed Chunks", summary.total_chunks)

                            if summary.pages_needing_ocr > 0:
                                st.info(f"ℹ️ {summary.pages_needing_ocr} page(s) contained little or no extractable text (scanned diagram/schematic). OCR recommended.")

                    except Exception as e:
                        st.error(f"Failed to process '{file.name}': {e}")


# ==========================================
# PAGE 5: REAL-TIME STREAMING VOICE COPILOT
# ==========================================
elif nav_choice == "🎙️ Voice Copilot":
    st.markdown('<div class="main-title">Real-Time Voice Copilot</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-title">Google Search–style voice input powered by local faster-whisper streaming, '
        'silence-based auto-submission, grounded RAG retrieval, and offline Windows SAPI5 speech synthesis.</div>',
        unsafe_allow_html=True
    )

    # 1. Ensure local streaming WebSocket server daemon is active on 127.0.0.1:8503
    if not voice_stream_server.is_running():
        voice_stream_server.start()

    # 2. System Health & Hardware Status Cards
    health = model_manager.get_system_health()
    stt_info = local_stt.get_engine_info()
    tts_info = local_tts.get_engine_info()
    ws_active = voice_stream_server.is_running()

    col_v1, col_v2, col_v3, col_v4 = st.columns(4)
    with col_v1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{'🟢 Active' if health['llm_available'] else '🔴 Inactive'}</div>
            <div class="metric-label">Local LLM</div>
            <p style="margin-top: 6px; font-size: 0.8rem; color: #94A3B8;"><code>{settings.LLM_MODEL}</code></p>
        </div>
        """, unsafe_allow_html=True)
    with col_v2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{'🟢 Active' if health['embedding_available'] else '🔴 Inactive'}</div>
            <div class="metric-label">Embeddings</div>
            <p style="margin-top: 6px; font-size: 0.8rem; color: #94A3B8;"><code>{settings.EMBEDDING_MODEL}</code></p>
        </div>
        """, unsafe_allow_html=True)
    with col_v3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{'🟢 Active' if stt_info['is_available'] else '🟡 Standby'}</div>
            <div class="metric-label">Streaming STT</div>
            <p style="margin-top: 6px; font-size: 0.8rem; color: #94A3B8;"><code>faster-whisper ({stt_info['model_size']}/{stt_info['device']})</code></p>
        </div>
        """, unsafe_allow_html=True)
    with col_v4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{'🟢 Live' if ws_active else '🔴 Inactive'}</div>
            <div class="metric-label">Voice Daemon</div>
            <p style="margin-top: 6px; font-size: 0.8rem; color: #94A3B8;"><code>ws://127.0.0.1:{settings.VOICE_STREAM_PORT}</code></p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown(
        '<div style="margin-top: 10px; margin-bottom: 16px; text-align: right;">'
        '<span class="privacy-badge">🔒 100% Air-Gapped Local Inference — Zero Audio or Prompt Transmission Outside Workstation</span>'
        '</div>',
        unsafe_allow_html=True
    )

    # 3. Interactive Real-Time Voice Console (Google Search-Style)
    available_docs = ["All Documents"] + [
        d["document_name"]
        for d in document_manager.metadata_store.list_documents()
        if d.get("status") == "indexed"
    ]

    console_html = render_voice_console_html(
        ws_host=settings.VOICE_STREAM_HOST,
        ws_port=settings.VOICE_STREAM_PORT,
        available_docs=available_docs,
        default_lang="auto",
        default_resp_lang="en"
    )
    components.html(console_html, height=840, scrolling=True)

    # 4. Fallback: Batch Audio File Upload & Inspection
    with st.expander("📁 Batch Audio File Ingestion & Diagnostics (Fallback Mode)", expanded=False):
        st.markdown(
            "<span style='color: #94A3B8; font-size: 0.9rem;'>"
            "Upload pre-recorded industrial audio files (.wav, .mp3, .m4a) for offline batch transcription and RAG verification."
            "</span>",
            unsafe_allow_html=True
        )

        fb_col1, fb_col2 = st.columns([2, 1])
        with fb_col1:
            uploaded_audio = st.file_uploader(
                "Select audio file:",
                type=["wav", "mp3", "m4a", "ogg"],
                key="fallback_audio_file_uploader",
                help="Supported: WAV, MP3, M4A, OGG. Max size: 25 MB."
            )
        with fb_col2:
            fb_lang = st.selectbox(
                "Input Language Hint:",
                ["Auto-Detect", "English", "Hindi (हिन्दी)", "Telugu (తెలుగు)"],
                key="fb_lang_hint"
            )
            fb_resp_lang = st.selectbox(
                "Answer Language:",
                ["English", "Hindi (हिन्दी)", "Telugu (తెలుగు)"],
                key="fb_resp_lang"
            )

        if uploaded_audio is not None:
            audio_bytes = uploaded_audio.getvalue()
            is_valid, val_err = local_stt.validate_audio_bytes(audio_bytes, filename=uploaded_audio.name)
            if not is_valid:
                st.error(f"⚠️ Audio validation error: {val_err}")
            else:
                st.audio(audio_bytes, format="audio/wav")
                if st.button("🎙️ Process Batch File with RAG", key="btn_process_fallback"):
                    lang_code = None
                    if "English" in fb_lang:
                        lang_code = "en"
                    elif "Hindi" in fb_lang:
                        lang_code = "hi"
                    elif "Telugu" in fb_lang:
                        lang_code = "te"

                    with st.spinner("Transcribing audio and searching technical knowledge base..."):
                        t_res = local_stt.transcribe_bytes(audio_bytes, filename=uploaded_audio.name, language=lang_code)
                        if t_res.is_success and t_res.text.strip():
                            st.write(f"**Recognized Technical Query:** *\"{t_res.text}\"*")
                            st.caption(f"Language: `{t_res.language}` (Confidence: {t_res.language_probability*100:.1f}%) | Duration: {t_res.duration_seconds:.2f}s")

                            resp_code = "en"
                            if "Hindi" in fb_resp_lang:
                                resp_code = "hi"
                            elif "Telugu" in fb_resp_lang:
                                resp_code = "te"

                            rag_res = rag_pipeline.answer_question(
                                question=t_res.text,
                                language=resp_code,
                                top_k=st.session_state.top_k,
                                temperature=st.session_state.temperature
                            )

                            st.markdown(
                                f"""<div style="background-color: #1E293B; border: 1px solid #0284C7; border-radius: 8px; padding: 18px 20px; margin: 14px 0; color: #F8FAFC; line-height: 1.6;">
                                    {rag_res.answer}
                                </div>""",
                                unsafe_allow_html=True
                            )

                            if local_tts.is_available() and rag_res.has_evidence:
                                wav_path = local_tts.synthesize_to_wav(rag_res.answer)
                                if wav_path and wav_path.exists():
                                    st.audio(str(wav_path), format="audio/wav")

                            if rag_res.citations:
                                st.markdown("##### 📌 Verifiable Source Citations:")
                                for cit in rag_res.citations:
                                    st.markdown(
                                        f"""<div class="citation-card">
                                            <div class="citation-header">
                                                <span class="citation-badge">{cit.source_id}</span>
                                                <span class="citation-doc">{cit.document_name}</span>
                                                <span class="citation-page">Page {cit.page_number}</span>
                                                <span class="citation-relevance">{cit.similarity * 100:.1f}% Match</span>
                                            </div>
                                            <div class="citation-snippet">{cit.snippet}</div>
                                        </div>""",
                                        unsafe_allow_html=True
                                    )
                        else:
                            st.warning(t_res.error_message or "No clear speech detected in recording.")


# ==========================================
# PAGE 6: SYSTEM STATUS
# ==========================================
elif nav_choice == "🖥️ System Status":
    st.markdown('<div class="main-title">System & Security Status</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Diagnostics for local inference daemons, vector store storage, and privacy isolation boundaries.</div>', unsafe_allow_html=True)

    health = model_manager.get_system_health()

    st.subheader("Local Inference Daemons")
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{'🟢 Active' if health['ollama_connected'] else '🔴 Inactive'}</div>
            <div class="metric-label">Ollama Local Service</div>
            <p style="margin-top: 8px; font-size: 0.85rem; color: #94A3B8;">
                Endpoint: <code>{settings.OLLAMA_BASE_URL}</code> (Loopback Only)
            </p>
        </div>
        """, unsafe_allow_html=True)
    with col_s2:
        all_ok = health["all_models_ready"]
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{'🟢 Ready' if all_ok else '⚠️ Incomplete'}</div>
            <div class="metric-label">Model Availability Status</div>
            <p style="margin-top: 8px; font-size: 0.85rem; color: #94A3B8;">
                LLM: <code>{settings.LLM_MODEL}</code> | Embed: <code>{settings.EMBEDDING_MODEL}</code>
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.subheader("Data & Persistence Boundaries")
    col_p1, col_p2 = st.columns(2)
    with col_p1:
        st.markdown(f"""
        - **ChromaDB Path:** `{settings.CHROMA_DIR}`
        - **Total Active Chunks:** `{vector_store.count()}`
        - **Collection Name:** `{settings.CHROMA_COLLECTION_NAME}`
        - **Embedding Dimensions:** `1,024` (Fixed BGE-M3)
        """)
    with col_p2:
        st.markdown(f"""
        - **SQLite Metadata DB:** `{settings.METADATA_DB_PATH}`
        - **Documents Storage:** `{settings.DOCUMENTS_DIR}`
        - **Logs Directory:** `{settings.LOGS_DIR}`
        - **Privacy Isolation:** `Active (No External Egress Allowed)`
        """)


# ==========================================
# PAGE 7: SETTINGS
# ==========================================
elif nav_choice == "⚙️ Settings":
    st.markdown('<div class="main-title">Configuration & Parameters</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Tune RAG hyperparameters, inspect directory mappings, and test inference connectivity.</div>', unsafe_allow_html=True)

    with st.expander("🛠️ RAG & Retrieval Parameters", expanded=True):
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            st.session_state.top_k = st.slider("Top-K Passages to Retrieve", 1, 10, st.session_state.top_k)
            st.caption("Number of context passages provided to Qwen3 during answer generation.")
        with col_c2:
            st.session_state.temperature = st.slider("Generation Temperature", 0.0, 1.0, float(st.session_state.temperature), step=0.05)
            st.caption("Lower temperature (0.1 - 0.2) enforces strictly factual, deterministic industrial responses.")

    with st.expander("🧪 Runtime Diagnostic Tests", expanded=False):
        c_t1, c_t2 = st.columns(2)
        with c_t1:
            if st.button("Test Qwen3 Local Inference"):
                with st.spinner("Generating sample response..."):
                    try:
                        ans = model_manager.test_llm_inference("State 'PLANTSATHI_ONLINE' if operational.")
                        st.success(f"Response: {ans}")
                    except Exception as e:
                        st.error(f"Inference test failed: {e}")
        with c_t2:
            if st.button("Test BGE-M3 Local Embeddings"):
                with st.spinner("Embedding test phrase..."):
                    try:
                        dim = model_manager.test_embedding_inference("Industrial pump check")
                        st.success(f"Embedding generated! Vector Dimension = {dim}")
                    except Exception as e:
                        st.error(f"Embedding test failed: {e}")

    with st.expander("⚠️ Danger Zone: Vector Store Reset", expanded=False):
        st.error("Resetting the vector store will permanently erase all indexed chunks from ChromaDB. Uploaded PDF source files will remain on disk.")
        confirm_reset = st.checkbox("I understand that this action is destructive and irreversible.", value=False)
        if st.button("🗑️ Reset Vector Database", disabled=not confirm_reset):
            try:
                vector_store.reset_vector_store(confirm=True)
                st.success("Vector store reset complete.")
                time.sleep(1)
                st.rerun()
            except Exception as e:
                st.error(f"Reset failed: {e}")


# ==========================================
# PAGE 8: ABOUT
# ==========================================
elif nav_choice == "ℹ️ About":
    st.markdown('<div class="main-title">About PlantSathi AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Privacy-First Multilingual and Multimodal Industrial Knowledge Copilot</div>', unsafe_allow_html=True)

    st.markdown("""
    ### 🏭 The Industrial Knowledge Challenge
    Modern industrial plants maintain millions of pages of technical knowledge across manuals, SOPs, safety bulletins, and maintenance logs. Technicians and operators frequently encounter three core friction points:
    1. **Knowledge Retrieval Latency:** Sifting through hundreds of pages during equipment downtime costs thousands of dollars per minute.
    2. **Language Inclusivity:** Technical manuals are almost universally written in English, creating cognitive friction for regional factory operators.
    3. **Confidentiality Restrictions:** Proprietary factory schematics, patented processing parameters, and trade secrets can never be transmitted to external cloud LLM APIs.

    ---

    ### 🛡️ Privacy-First Architecture
    PlantSathi AI is engineered to operate 100% offline using locally running neural models:
    - **No Cloud API Egress:** Documents, queries, and embeddings never leave the local machine.
    - **Dense Multilingual Retrieval:** BGE-M3 produces 1,024-dimensional semantic embeddings locally.
    - **Grounded Reasoning:** Qwen3 (4B parameters) synthesizes answers backed strictly by retrieved document passages.
    - **Verifiable Citations:** Every claim is mapped to its exact source manual and physical page number.
    - **Optimized for 4GB VRAM:** Carefully architected to execute on accessible consumer workstations (Intel i5 + NVIDIA RTX 3050 4GB).

    ---

    ### 🎙️ Offline Voice Architecture (Phase 4 Ready)
    - **Speech-to-Text (STT):** Local Whisper / faster-whisper architecture for hands-free audio transcription without internet.
    - **Text-to-Speech (TTS):** Windows native SAPI5 speech synthesis for audible factory floor readouts.
    - **Zero Data Leakage:** Audio input and output streams are generated locally on disk and never leave the device.
    """)
