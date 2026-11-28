"""Program Files Packaging Script for PlantSathi AI.

Copies clean, runnable source code into submission/03_Program_Files/:
- Strict exclusion of .venv, .git, __pycache__, runtime databases, and personal files (DSA.pdf).
- Includes all required src/, tests/, docs/, examples/ (Pump P-101 synthetic manual), and scripts/.
- Creates necessary directory placeholders so the app initializes cleanly on a fresh machine.
- Generates a dedicated student/evaluator README.md with clear PowerShell setup instructions.
"""

import os
import shutil
from pathlib import Path

SOURCE_ROOT = Path(".")
TARGET_DIR = Path("submission/03_Program_Files")

def package():
    print("Packaging clean, runnable program files into submission/03_Program_Files/...")

    # Clear target if exists
    if TARGET_DIR.exists():
        shutil.rmtree(TARGET_DIR)
    TARGET_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Root files to copy
    root_files = [
        "app.py",
        "config.py",
        "requirements.txt",
        ".env.example",
        ".gitignore"
    ]

    for rf in root_files:
        src_path = SOURCE_ROOT / rf
        if src_path.exists():
            shutil.copy2(src_path, TARGET_DIR / rf)
            print(f"  Copied root file: {rf}")

    # 2. Directories to copy recursively with filter
    dirs_to_copy = ["src", "tests", "docs", "scripts"]

    def ignore_filter(dirpath, contents):
        ignored = []
        for c in contents:
            if c in ["__pycache__", ".pytest_cache", ".git"] or c.endswith(".pyc") or c.endswith(".log"):
                ignored.append(c)
        return ignored

    for d in dirs_to_copy:
        src_d = SOURCE_ROOT / d
        dst_d = TARGET_DIR / d
        if src_d.exists():
            shutil.copytree(src_d, dst_d, ignore=ignore_filter)
            print(f"  Copied directory: {d}/")

    # 3. Examples directory: copy ONLY synthetic Pump P-101 and manual md
    dst_ex = TARGET_DIR / "examples"
    dst_ex.mkdir(parents=True, exist_ok=True)
    for ex_file in ["Pump_P101_Operation_Manual.pdf", "synthetic_demo_manual.md"]:
        src_ex = SOURCE_ROOT / "examples" / ex_file
        if src_ex.exists():
            shutil.copy2(src_ex, dst_ex / ex_file)
            print(f"  Copied example: examples/{ex_file}")

    # 4. Create empty runtime directory skeletons with .gitkeep
    runtime_dirs = [
        "data/app_db",
        "data/chroma_db",
        "data/documents",
        "data/audio_in",
        "data/audio_out",
        "logs"
    ]
    for rd in runtime_dirs:
        p = TARGET_DIR / rd
        p.mkdir(parents=True, exist_ok=True)
        (p / ".gitkeep").touch()
        print(f"  Created runtime skeleton: {rd}/.gitkeep")

    # 5. Create clean Program README.md with clear PowerShell instructions
    readme_content = r"""# 🏭 PlantSathi AI — Program Files & Execution Guide

## Student & Course Information
- **Student Name:** Atul Kumar
- **Roll Number:** 124ad0020
- **Faculty Guide:** Dr. Krishnaiah J (Course Instructor, Industry 4.0)
- **Department:** Department of Computer Science and Engineering
- **Institution:** Indian Institute of Information Technology, Design and Manufacturing, Kurnool (IIITDM Kurnool)
- **Course:** Industry 4.0 (IND401)
- **Academic Year:** 2026
- **Project Title:** PlantSathi AI: Privacy-First Multilingual and Multimodal Industrial Knowledge Copilot

---

## 1. Prerequisites & Environment Setup

This application is designed to run **100% locally on on-premises workstation hardware** without external cloud APIs.

### Hardware Requirements:
- **OS:** Windows 10 / 11 64-bit (or Ubuntu 22.04 LTS)
- **CPU:** Intel Core i5 / AMD Ryzen 5 or higher
- **RAM:** 16 GB System Memory
- **GPU (Recommended):** NVIDIA GPU with 4+ GB VRAM (e.g. RTX 3050 Laptop GPU)
- **Python:** Python 3.10 to 3.13 64-bit

---

## 2. Step-by-Step Installation (Windows PowerShell)

### Step 1: Install & Launch Ollama
1. Download and install Ollama for Windows from [https://ollama.ai/](https://ollama.ai/).
2. Verify Ollama is running on loopback (`http://127.0.0.1:11434`):
   ```powershell
   curl.exe http://127.0.0.1:11434/api/tags
   ```
3. Pull the required open-source local AI models:
   ```powershell
   # 1. Text Generation LLM (Qwen3 4B Instruct, ~2.5 GB)
   ollama pull qwen3:4b-instruct

   # 2. Multilingual Dense Embedding Model (BAAI BGE-M3, ~1.1 GB)
   ollama pull bge-m3
   ```

### Step 2: Configure Python Virtual Environment
Open PowerShell in the `03_Program_Files` directory:
```powershell
# Create virtual environment
python -m venv .venv

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
python -m pip install -r requirements.txt
```

### Step 3: Configure Environment Variables
Copy the template configuration file:
```powershell
Copy-Item .env.example .env
```
*(Default settings bind Ollama to `http://127.0.0.1:11434` and the streaming voice daemon to `ws://127.0.0.1:8503`).*

---

## 3. Running the Application

Launch the Streamlit web dashboard:
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```
Open your browser and navigate to:
```
http://127.0.0.1:8501
```

---

## 4. Ingesting the Demo Industrial Manual

1. In the sidebar, select **📥 Document Management**.
2. Click **Browse files** and upload `examples/Pump_P101_Operation_Manual.pdf`.
3. Set the metadata fields:
   - **Equipment Tag:** `P-101`
   - **Department:** `Mineral Processing`
   - **Document Type:** `Manual`
4. Click **Start Secure Ingestion & Indexing**.
5. Once indexed, navigate to **💬 Ask PlantSathi** and test inquiries:
   - *"What lubricant oil is required for pump P-101 bearings and what is the sump capacity?"*
   - *"How do I diagnose and fix excessive bearing temperature fault code E-101?"*
   - *"What is the mandatory Lockout/Tagout (LOTO) isolation sequence before maintenance?"*

---

## 5. Running the Automated Test Suite

To verify system health and test regression integrity:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
All 58 unit, integration, and security tests should pass with 100% success rate.

---

## 6. Directory Structure Overview
```text
03_Program_Files/
├── app.py                     # Streamlit enterprise multi-page application
├── config.py                  # Environment settings fallback bridge
├── requirements.txt           # Python dependency specifications
├── README.md                  # Installation and operational instructions
├── .env.example               # Template environment configuration
├── src/                       # Modular source code package
│   ├── core/                  # Ollama client, model manager, config
│   ├── database/              # SQLite metadata store & query telemetry
│   ├── embeddings/            # BGE-M3 embedding service & batching
│   ├── ingestion/             # PyMuPDF loader, text cleaner, page chunker
│   ├── rag/                   # Grounded RAG pipeline, prompts, citation validator
│   ├── retrieval/             # Semantic retriever & ChromaDB persistent store
│   ├── security/              # Privacy boundaries, loopback guard, injection disarmer
│   ├── utils/                 # Logging configurations
│   └── voice/                 # Streaming WebSocket server, faster-whisper, SAPI5 TTS
├── tests/                     # 58 automated unit, integration, and regression tests
├── docs/                      # Architecture, development, and evaluation documentation
├── examples/                  # Synthetic Centrifugal Pump P-101 technical manual
└── scripts/                   # Demo PDF generation and evaluation benchmark scripts
```
"""

    with open(TARGET_DIR / "README.md", "w", encoding="utf-8") as f:
        f.write(readme_content)
    print("  Generated dedicated Program Files README.md!")

    print("Program files packaging complete!")

if __name__ == "__main__":
    package()
