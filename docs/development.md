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

## 4. Hardware Management (4 GB VRAM Constraints)

Because the development environment has 4 GB VRAM, observe the following engineering guidelines:
1. **Model Concurrency:** `qwen3:4b-instruct` takes approximately 2.5 GB VRAM in Q4_K_M quantization. `bge-m3` requires ~1.1 GB. Both can co-exist within 3.6 GB VRAM, but during heavy batch embedding, memory spikes can occur.
2. **Embedding Batching:** `EmbeddingService` batches embedding requests in chunks of 16 items. If VRAM is constrained, reduce batch size to 8 in `src/embeddings/embedding_service.py`.
3. **Inference Context Window:** The default context limit is managed by Ollama without loading bloated multi-turn contexts into GPU memory.

---

## 5. Troubleshooting & Common Pitfalls

| Symptom | Root Cause | Solution |
| :--- | :--- | :--- |
| `OllamaConnectionError: Cannot reach local Ollama` | The Ollama background service is not running. | Run `ollama serve` in a separate PowerShell window or start the Ollama desktop app. |
| `SecurityException: Endpoint is not a loopback address` | `OLLAMA_BASE_URL` was pointed to a non-localhost domain. | PlantSathi AI blocks external endpoints. Set `OLLAMA_BASE_URL=http://127.0.0.1:11434`. |
| `Duplicate document detected` warning | The uploaded file has the same SHA-256 hash as an existing indexed PDF. | If updating the document, check **Force Reindexing** in Document Management. |
| Streamlit page says "No documents indexed" | ChromaDB vector store has 0 active chunks. | Go to **Document Management** and ingest `examples/Pump_P101_Operation_Manual.pdf`. |
| Incomplete test citations or missing pages | Using an older draft PDF without 1-based page headers. | Run `& ".\.venv\Scripts\python.exe" scripts/generate_demo_pdf.py` to regenerate the clean 5-page manual. |
