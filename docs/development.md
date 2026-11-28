# PlantSathi AI — Local Development & Operations Guide

## 1. Development Machine Baseline

The application is tuned and verified for the following workstation configuration:
- **Operating System:** Windows 11 64-bit
- **Processor:** Intel Core i5-12500H (12 Cores / 16 Threads)
- **System Memory:** 16 GB DDR4/DDR5 RAM
- **Dedicated GPU:** NVIDIA GeForce RTX 3050 Laptop GPU (4 GB VRAM)
- **Local AI Runtime:** Ollama (Version >= 0.3.0)
- **Virtual Environment:** Python 3.13 (`plantsathi-ai\.venv`)

---

## 2. Setting Up the Environment

### Step 1: Confirm Ollama and Models
Ensure Ollama is running locally:
```powershell
curl.exe http://127.0.0.1:11434/api/tags
```
Verify the following models appear in the response:
- `qwen3:4b-instruct` (Answer synthesis & multilingual reasoning)
- `bge-m3` or `bge-m3:latest` (Dense multilingual embeddings)

If missing, install them locally:
```powershell
ollama pull qwen3:4b-instruct
ollama pull bge-m3
```

### Step 2: Virtual Environment Configuration
Use the dedicated project `.venv`:
```powershell
# Open terminal inside project root
cd "C:\Users\Atul kumar\Documents\project\plantsathi-ai"

# Install dependencies into project's .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
```

### Step 3: Run the Verification Test Suite
Execute the comprehensive pytest suite:
```powershell
& ".\.venv\Scripts\python.exe" -m pytest -v
```

---

## 3. Running PlantSathi AI

Launch the Streamlit enterprise application locally:
```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```
Open your browser and navigate to:
```
http://127.0.0.1:8501
```

---

## 4. Hardware Management & Voice Architecture (4 GB VRAM Constraints)

Because the development environment has 4 GB VRAM (RTX 3050 Laptop GPU), observe the following engineering guidelines:
1. **Model Concurrency:** `qwen3:4b-instruct` takes approximately 2.5 GB VRAM in Q4_K_M quantization. `bge-m3` requires ~1.1 GB. Both co-exist smoothly within 3.6 GB VRAM.
2. **STT CPU Execution:** By default, `faster-whisper` is configured with `STT_DEVICE=cpu` and `STT_COMPUTE_TYPE=int8`. This prevents VRAM thrashing between Ollama and CTranslate2, delivering 1.5–3.5 second transcription times without using GPU memory.
3. **Optional CUDA STT:** If Ollama is idle or GPU memory is available, set `STT_DEVICE=cuda` and `STT_COMPUTE_TYPE=float16` in `.env` for sub-second transcription.
4. **Embedding Batching:** `EmbeddingService` batches embedding requests in chunks of 16 items. If VRAM is constrained, reduce batch size to 8 in `src/embeddings/embedding_service.py`.
5. **Speech Synthesis (TTS):** Windows native SAPI5 runs out-of-process via standard Windows audio subsystem, consuming 0 MB VRAM.

---

## 5. Real-Time Streaming Voice Copilot Operations

### Step 1: Real-Time Google Search–Style Streaming Voice
1. Launch the application:
   ```powershell
   & ".\.venv\Scripts\python.exe" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
   ```
2. Navigate to **🎙️ Voice Copilot** in the sidebar.
3. Observe the system status indicators at the top:
   - **Local LLM Engine:** Ready (`qwen3:4b-instruct`)
   - **Embedding Engine:** Ready (`bge-m3`)
   - **Streaming STT Engine:** Ready (`faster-whisper` on CPU int8)
   - **Streaming Voice Daemon:** Active (`ws://127.0.0.1:8503`)
4. In the **⚡ Real-Time Streaming Voice** tab, click **Start Listening**.
5. When prompted, grant microphone access to `http://127.0.0.1:8501`.
6. Speak clearly:
   - *"What is the normal operating temperature for pump P-101?"*
   - *"What are the mandatory PPE requirements before maintenance?"*
7. Observe words appearing progressively in real time in the transcript panel.
8. When you stop speaking, the system automatically detects ~1.2 seconds of silence, finalizes the question, and submits it to the grounded RAG pipeline.
9. Review the generated answer with verified `[Manual, Page X]` source citations and listen to the offline SAPI5 audio response.
10. If **Continuous Voice Conversation** is checked, the system suppresses the microphone during TTS playback to avoid audio feedback, then automatically resumes listening once speaking completes.

### Step 2: Fallback Audio File Upload
If WebSockets or microphone streams are restricted by enterprise browser policy:
1. Switch to the **📁 Batch Audio File Upload (Fallback)** tab.
2. Upload any `.wav`, `.mp3`, `.m4a`, or `.ogg` recording up to 25 MB.
3. Click **Transcribe Uploaded Audio** and proceed with the confirmation step.

---

## 6. WebSocket Protocol Specification

The streaming voice daemon runs asynchronously on `ws://127.0.0.1:8503`:

| Direction | Event Name | Payload / Description |
| :--- | :--- | :--- |
| **Client → Server** | `action: "start"` | `{"action": "start", "language": "en", "auto_submit": true, "auto_speak": true, "continuous_mode": false}` |
| **Client → Server** | `Binary PCM Chunk` | Raw 16kHz 16-bit mono PCM bytes (typically 250ms / 8,000 bytes) |
| **Client → Server** | `action: "stop"` | `{"action": "stop"}` (Manual user cancel/stop) |
| **Client → Server** | `action: "tts_playback_finished"` | Notifies server that client-side audio player finished speaking (triggers continuous listening) |
| **Server → Client** | `type: "connected"` | `{"type": "connected", "offline_enforced": true, "server_version": "1.2.0"}` |
| **Server → Client** | `type: "state_change"` | `{"type": "state_change", "state": "listening" \| "processing" \| "speaking" \| "idle"}` |
| **Server → Client** | `type: "partial_transcript"` | `{"type": "partial_transcript", "text": "...", "is_speech": true, "speech_duration": 2.1}` |
| **Server → Client** | `type: "final_transcript"` | `{"type": "final_transcript", "text": "...", "reason": "silence_timeout"}` |
| **Server → Client** | `type: "rag_result"` | `{"type": "rag_result", "answer": "...", "has_evidence": true, "citations": [...]}` |
| **Server → Client** | `type: "tts_audio"` | `{"type": "tts_audio", "audio_base64": "...", "format": "audio/wav"}` |

---

## 7. Troubleshooting & Common Pitfalls

| Symptom | Root Cause | Solution |
| :--- | :--- | :--- |
| `OllamaConnectionError: Cannot reach local Ollama` | The Ollama background service is not running. | Run `ollama serve` in a separate PowerShell window or start the Ollama desktop app. |
| `SecurityException: Endpoint is not a loopback address` | `OLLAMA_BASE_URL` was pointed to a non-localhost domain. | PlantSathi AI blocks external endpoints. Set `OLLAMA_BASE_URL=http://127.0.0.1:11434`. |
| `Duplicate document detected` warning | The uploaded file has the same SHA-256 hash as an existing indexed PDF. | If updating the document, check **Force Reindexing** in Document Management. |
| Streamlit page says "No documents indexed" | ChromaDB vector store has 0 active chunks. | Go to **Document Management** and ingest `examples/Pump_P101_Operation_Manual.pdf`. |
| Microphone recording button doesn't respond | Browser microphone permissions blocked. | Click the site settings / lock icon in your browser URL bar and allow Microphone for `127.0.0.1`. |
| `faster-whisper` PyAV open error | Modern PyAV dropped `metadata_errors` argument. | PlantSathi AI includes an automatic compatibility shim in `src/voice/speech_to_text.py`. |
| Indic text (Hindi/Telugu) audio skips characters | Windows desktop SAPI5 lacks Indic phonemes. | Normal behavior for Windows desktop SAPI5 voices (David, Zira). Written answer contains authoritative text. |
