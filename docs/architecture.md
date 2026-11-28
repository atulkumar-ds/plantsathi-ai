# PlantSathi AI — System Architecture Document
**Version:** 1.0.0 (Production-Minded V1)  
**Security Classification:** Air-Gapped / Privacy-First Industrial Architecture

---

## 1. High-Level Architectural Vision

PlantSathi AI is an on-premises, privacy-first industrial knowledge management and decision-support copilot designed for Industry 4.0 applications. It enables factory personnel, technicians, and maintenance engineers to query confidential plant documentation (equipment manuals, SOPs, piping and instrumentation diagrams, safety regulations, and historical incident logs) without transmitting data to third-party cloud LLM APIs.

```
+-----------------------------------------------------------------------------------+
|                            OPERATOR / WORKER INTERFACE                            |
|             (Streamlit Web UI / Desktop Browser at http://127.0.0.1:8501)         |
+-----------------------------------------------------------------------------------+
       |                                                            ^
       | 1. Query & Language Preference                             | 8. Grounded Answer
       v                                                            |    + Citations [S1]
+-----------------------------------------------------------------------------------+
|                        GROUNDED INDUSTRIAL RAG PIPELINE                           |
|                        (src/rag/pipeline.py)                                      |
+-----------------------------------------------------------------------------------+
       |                                  ^                         |
       | 2. Input Validation              | 6. Formatted Passages   | 7. Citations Check
       v                                  |                         v
+-----------------------------+    +------------------+    +------------------------+
| LOCAL SEMANTIC RETRIEVER    |    |  CONTEXT BUILDER |    |  CITATION VALIDATOR    |
| (src/retrieval/retriever.py)|    |  (src/rag/       |    |  (src/rag/citation_    |
|                             |    |   prompts.py)    |    |   validator.py)        |
+-----------------------------+    +------------------+    +------------------------+
       |                                  |                         ^
       | 3. Query Text                    | 5. Top-K Chunks         | Raw Answer
       v                                  |                         |
+-----------------------------+    +------------------+    +------------------------+
| BGE-M3 EMBEDDING SERVICE    |    | PERSISTENT STORE |    | QWEN3 GENERATION ENGINE|
| (src/embeddings/            |    | (ChromaDB HNSW)  |    | (src/core/             |
|  embedding_service.py)      |    | (src/retrieval/  |    |  ollama_client.py)     |
| 1,024-Dim Dense Vector      |    |  vector_store.py)|    | 4B Parameter LLM       |
+-----------------------------+    +------------------+    +------------------------+
       |                                  ^                         |
       | 4. Vector Query (Cosine Dist)    |                         |
       +----------------------------------+                         |
                                                                    |
                                  +---------------------------------+
                                  | Local Ollama Daemon (Port 11434)
                                  v
```

---

## 2. Core Architectural Components & Responsibilities

### 2.1 Ingestion Engine (`src/ingestion/`)
- **`pdf_loader.py`**:
  - Employs PyMuPDF (`fitz`) for fast, local binary parsing of industrial PDFs.
  - Extracts text strictly page-by-page, preserving 1-based physical page provenance.
  - Inspects page contents for low character counts (< 50 chars) to flag pages requiring OCR (e.g., scanned diagrams or blueprints).
  - Handles encrypted or corrupted files gracefully without crashing the application.
- **`text_cleaner.py`**:
  - Normalizes Unicode to standard NFC representation.
  - Guarantees full script preservation for Indic languages (Hindi Devanagari and Telugu).
  - Strips null bytes and malicious control characters while preserving paragraph boundaries.
- **`chunker.py`**:
  - Implements page-aware paragraph chunking (target ~800 characters, ~120 characters overlap).
  - **Non-Negotiable Provenance Rule:** Chunks never cross page boundaries. A single chunk can only contain text from exactly one physical page, guaranteeing 100% verifiable citations.
- **`document_manager.py`**:
  - Coordinates upload validation, SHA-256 fingerprinting, duplicate detection, local storage, vector indexing, and metadata registration.

### 2.2 Local Inference & Model Connectivity (`src/core/`)
- **`ollama_client.py`**:
  - Communicates directly with the local loopback Ollama daemon (`http://127.0.0.1:11434`).
  - Implements defensive timeouts and custom exceptions (`OllamaConnectionError`, `OllamaInferenceError`).
  - Enforces local loopback validation; attempts to route to external or cloud endpoints trigger immediate hard aborts.
- **`model_manager.py`**:
  - Tracks local GPU / VRAM limits (4GB NVIDIA RTX 3050).
  - Validates model availability on startup (`qwen3:4b-instruct` and `bge-m3`).

### 2.3 Local Vector Database (`src/retrieval/`)
- **`vector_store.py`**:
  - Built on ChromaDB persistent client pointing to `data/chroma_db/`.
  - Disables all anonymous telemetry.
  - Indexes precomputed vectors (never lets ChromaDB fetch remote models).
  - Implements idempotent upserts and document-level chunk deletion.
- **`retriever.py`**:
  - Embeds queries into 1,024-dimensional space via local BGE-M3.
  - Computes cosine similarity, filters low-relevance noise, and formats passages with deterministic source tags (`[S1]`, `[S2]`).

### 2.4 Grounded RAG & Verifiable Citations (`src/rag/`)
- **`prompts.py`**:
  - Implements strict industrial safety system instructions:
    - Never override approved SOPs.
    - Never advise bypassing interlocks, emergency stops, or PPE.
    - Require factual claims to cite `[S1]`, `[S2]`.
    - Enforce explicit abstention when evidence is insufficient.
- **`citation_validator.py`**:
  - Scans model answers for cited identifiers.
  - Cross-references identifiers against retrieved passages.
  - Maps valid tags to human-readable citations: `[Pump_Manual.pdf, Page 3]`.
  - Flags fabricated/hallucinated source IDs.
- **`pipeline.py`**:
  - Coordinates end-to-end question answering, latency tracking, telemetry logging, and abstention handling.

### 2.5 Metadata & Provenance Store (`src/database/`)
- **`metadata_store.py`**:
  - SQLite database (`data/app_db/plantsathi_metadata.sqlite3`).
  - Thread-safe storage for document registry and query telemetry.
  - Powers real-time dashboard analytics (no fake statistics).

### 2.6 Security & Privacy Boundaries (`src/security/`)
- **`privacy.py`**:
  - Loopback IP enforcement (strictly 127.0.0.1 / localhost).
  - Path traversal neutralization for filenames.
  - Untrusted context block sanitization to disarm prompt injection attacks.
  - Zero cloud egress validation.

### 2.7 Real-Time Streaming Voice Engine (`src/voice/`)
- **`streaming_transcriber.py`**:
  - `StreamingAudioBuffer`: Circular in-memory buffer with thread safety, dynamic RMS volume tracking, and speech/silence transition detection.
  - `StreamingTranscriber`: Sliding-window greedy int8 inference using local `faster-whisper` on CPU (saving 100% of GPU VRAM for LLM/Embeddings). Includes token-based n-gram phrase deduplication to prevent repeated words across incremental updates.
- **`voice_stream_server.py`**:
  - Async WebSocket server listening on `127.0.0.1:8503` inside a daemon thread.
  - `VoiceStreamSession`: Manages client state, receives raw 16kHz 16-bit mono PCM chunks, dispatches live JSON partial events, triggers the grounded RAG pipeline upon silence detection, synthesizes offline SAPI5 speech, and transmits base64 audio back to the browser.
  - Strict loopback IP binding and Origin header firewall (`LOCAL_ORIGINS`).
- **`component/realtime_voice_console.py`**:
  - Embedded zero-cloud HTML5/JS Web Audio interface using `st.components.v1.html`.
  - Captures 16kHz PCM audio via browser `AudioContext` and `ScriptProcessorNode`.
  - Multi-ring dynamic energy ripple visualizer reacting to voice amplitude.
  - Progressive transcript display, countdown timer, manual edit option, in-browser audio player with "Stop Speaking", and feedback-suppressed continuous conversation loop.
- **`stt_engine.py` & `tts_engine.py`**:
  - Fallback batch speech recognition and offline Windows SAPI5 speech synthesis.
