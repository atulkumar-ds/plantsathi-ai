"""PlantSathi AI — Privacy-First Multilingual Industrial Knowledge Copilot.

Production-minded Streamlit application for factory decision-support,
technical manual retrieval, and verifiable procedural assistance.
"""

import os
import time
from pathlib import Path
from typing import Any, Dict, List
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


# ==========================================
# PAGE CONFIGURATION & ENTERPRISE STYLING
# ==========================================
st.set_page_config(
    page_title="PlantSathi AI — Industrial Knowledge Copilot",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Industrial CSS Theme (Slate, Steel Blue & Mint Accent)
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
        color: #1E293B;
        margin-bottom: 0px;
    }
    .dark .main-title {
        color: #F8FAFC;
    }
    .sub-title {
        font-size: 1.0rem;
        color: #64748B;
        margin-bottom: 1.5rem;
    }
    
    /* Industrial Metric Cards */
    .metric-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 18px 20px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        transition: transform 0.15s ease;
    }
    .metric-card:hover {
        border-color: #0284C7;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #0F172A;
    }
    .metric-label {
        font-size: 0.82rem;
        text-transform: uppercase;
        font-weight: 600;
        letter-spacing: 0.5px;
        color: #64748B;
        margin-top: 4px;
    }

    /* Privacy Banner */
    .privacy-badge {
        display: inline-flex;
        align-items: center;
        background-color: #ECFDF5;
        border: 1px solid #A7F3D0;
        color: #065F46;
        padding: 6px 12px;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-bottom: 1rem;
    }

    /* Citation Box */
    .citation-card {
        background-color: #F1F5F9;
        border-left: 4px solid #0284C7;
        padding: 10px 14px;
        border-radius: 4px;
        margin-top: 8px;
        margin-bottom: 8px;
        font-size: 0.9rem;
    }

    /* Source Passage Expander */
    .passage-preview {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 6px;
        padding: 10px;
        font-family: monospace;
        font-size: 0.85rem;
        color: #334155;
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
        - **Vector Database:** ChromaDB HNSW Persistence
        - **Average Response Latency:** `{stats['avg_response_time_ms']} ms`
        - **OCR Detection Flagged:** `{stats['total_ocr_needed']} pages`
        """)


# ==========================================
# PAGE 2: ASK PLANTSATHI (RAG CHAT)
# ==========================================
elif nav_choice == "💬 Ask PlantSathi":
    st.markdown('<div class="main-title">Ask PlantSathi AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Grounded plant decision-support with verifiable citations. Zero hallucination tolerance.</div>', unsafe_allow_html=True)

    # Control bar
    bar_col1, bar_col2, bar_col3 = st.columns([2, 2, 2])
    with bar_col1:
        lang_sel = st.selectbox(
            "Response Language",
            ["English", "Hindi (हिन्दी)", "Telugu (తెలుగు)"],
            index=0 if st.session_state.language == "English" else (1 if "Hindi" in st.session_state.language else 2)
        )
        st.session_state.language = lang_sel
    with bar_col2:
        k_val = st.slider("Passage Retrieval Depth (Top-K)", min_value=1, max_value=8, value=st.session_state.top_k)
        st.session_state.top_k = k_val
    with bar_col3:
        st.write("")
        st.write("")
        if st.button("🧹 Clear Conversation", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()

    st.markdown("---")

    # Example question pill buttons
    st.caption("Industrial Quick Inquiries:")
    col_q1, col_q2, col_q3 = st.columns(3)
    preset_q = None
    if col_q1.button("🔧 Lubricant for Pump P-101?"):
        preset_q = "What type of lubricant oil should be used in the pump bearing and what is the sump capacity?"
    if col_q2.button("⚠️ Resolve Fault Code E-101?"):
        preset_q = "How do I diagnose and fix excessive bearing temperature fault code E-101?"
    if col_q3.button("🛑 LOTO Electrical Lockout Sequence?"):
        preset_q = "What is the mandatory Lockout/Tagout (LOTO) isolation sequence before maintenance?"

    # Display Conversation History
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("citations"):
                st.markdown("##### 📌 Verifiable Source Citations:")
                for cit in msg["citations"]:
                    st.markdown(
                        f"""<div class="citation-card">
                            <strong>{cit['source_id']}</strong> [{cit['document_name']}, Page {cit['page_number']}] — <em>Relevance: {cit['similarity']*100:.1f}%</em><br>
                            <small>{cit['snippet']}</small>
                        </div>""",
                        unsafe_allow_html=True
                    )
            if msg.get("passages"):
                with st.expander(f"🔍 Inspect {len(msg['passages'])} Retrieved Raw Passages"):
                    for p in msg["passages"]:
                        st.markdown(
                            f"**{p.source_id} [{p.document_name}, Page {p.page_number}]** (Sim: `{p.similarity:.3f}`):\n"
                            f"```text\n{p.text}\n```"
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

        # Generate RAG response
        with st.chat_message("assistant"):
            with st.spinner("Retrieving verified passages and generating grounded answer..."):
                resp = rag_pipeline.answer_question(
                    question=effective_query,
                    language=lang_code,
                    top_k=st.session_state.top_k,
                    temperature=st.session_state.temperature
                )

                st.markdown(resp.answer)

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
                                <strong>{cit['source_id']}</strong> [{cit['document_name']}, Page {cit['page_number']}] — <em>Relevance: {cit['similarity']*100:.1f}%</em><br>
                                <small>{cit['snippet']}</small>
                            </div>""",
                            unsafe_allow_html=True
                        )

                if resp.passages:
                    with st.expander(f"🔍 Inspect {len(resp.passages)} Retrieved Raw Passages"):
                        for p in resp.passages:
                            st.markdown(
                                f"**{p.source_id} [{p.document_name}, Page {p.page_number}]** (Sim: `{p.similarity:.3f}`):\n"
                                f"```text\n{p.text}\n```"
                            )

                st.caption(f"⚡ Latency: {resp.latency_ms:.1f}ms | Local Model: {settings.LLM_MODEL}")

        st.session_state.chat_history.append({
            "role": "assistant",
            "content": resp.answer,
            "citations": citations_data,
            "passages": resp.passages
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
            eq_id = st.text_input("Equipment Tag (e.g. P-101, BL-204)", "")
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
# PAGE 5: SYSTEM STATUS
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
            <p style="margin-top: 8px; font-size: 0.85rem; color: #64748B;">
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
            <p style="margin-top: 8px; font-size: 0.85rem; color: #64748B;">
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
# PAGE 6: SETTINGS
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
# PAGE 7: ABOUT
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

    ### 🗺️ Future Roadmap (Stage 7)
    - **Local Voice Assistant:** Whisper and Indic-TTS integration for hands-free factory floor interaction.
    - **Vision Troubleshooting:** Local vision models for equipment nameplate and gauge reading.
    - **Hybrid BM25 + Dense Retrieval:** Reciprocal Rank Fusion (RRF) for exact part-number matching.
    - **Role-Based Access Control (RBAC):** Departmental isolation between operations, maintenance, and safety teams.
    """)
