"""Academic Presentation PPTX Generator for PlantSathi AI.

Generates PlantSathi_AI_Presentation.pptx:
- 16:9 widescreen layout (13.333 x 7.5 inches)
- Professional Industry 4.0 Dark Navy / Slate / Steel Blue palette
- 16 comprehensive slides following college submission requirements
- Real embedded application screenshots from docs/screenshots/
- Clear technical cards, metric comparisons, and speaker notes
"""

import os
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

PPTX_OUTPUT_PATH = Path("submission/02_Presentation/PlantSathi_AI_Presentation.pptx")
PPTX_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

SCREENSHOTS_DIR = Path("docs/screenshots")

# Palette Constants
BG_DARK = RGBColor(15, 23, 42)      # #0F172A (Slate 900)
CARD_BG = RGBColor(30, 41, 59)      # #1E293B (Slate 800)
CARD_BORDER = RGBColor(51, 65, 85)  # #334155 (Slate 700)
TEXT_LIGHT = RGBColor(248, 250, 252)# #F8FAFC (Slate 50)
TEXT_MUTED = RGBColor(148, 163, 184)# #94A3B8 (Slate 400)
ACCENT_BLUE = RGBColor(56, 189, 248)# #38BDF8 (Sky 400)
ACCENT_MINT = RGBColor(52, 211, 153)# #34D399 (Emerald 400)
ACCENT_ORANGE = RGBColor(251, 146, 60)# #FB923C (Orange 400)

def set_slide_background(slide):
    """Fill slide background with dark slate."""
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = BG_DARK

def add_header(slide, title_text, category_text="INDUSTRY 4.0 INDIVIDUAL PROJECT"):
    """Standard header for content slides."""
    # Category / Super-title
    cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.5), Inches(0.3))
    tf_c = cat_box.text_frame
    tf_c.word_wrap = True
    p_c = tf_c.paragraphs[0]
    p_c.text = category_text.upper()
    p_c.font.size = Pt(9.5)
    p_c.font.bold = True
    p_c.font.color.rgb = ACCENT_BLUE

    # Slide Title
    title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.65), Inches(11.5), Inches(0.6))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True
    p_t = tf_t.paragraphs[0]
    p_t.text = title_text
    p_t.font.size = Pt(22)
    p_t.font.bold = True
    p_t.font.color.rgb = TEXT_LIGHT

def add_card(slide, left, top, width, height, title="", border_color=CARD_BORDER):
    """Add a card container with rounded rectangle."""
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_BG
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1)
    if title:
        # Title text box inside card
        tb = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(0.15), width - Inches(0.4), Inches(0.35))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = ACCENT_BLUE
    return shape

def create_presentation():
    print("Generating comprehensive academic presentation PPTX...")
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # ==========================================
    # SLIDE 1: TITLE SLIDE
    # ==========================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_background(s1)

    # Main Card
    add_card(s1, Inches(1.0), Inches(1.0), Inches(11.333), Inches(5.5), border_color=ACCENT_BLUE)

    tb = s1.shapes.add_textbox(Inches(1.4), Inches(1.4), Inches(10.5), Inches(2.2))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = "INDUSTRY 4.0 — INDIVIDUAL PROJECT DEFENSE (2026)"
    p0.font.size = Pt(11)
    p0.font.bold = True
    p0.font.color.rgb = ACCENT_BLUE
    p0.space_after = Pt(10)

    p1 = tf.add_paragraph()
    p1.text = "PlantSathi AI: Privacy-First Multilingual and Multimodal Industrial Knowledge Copilot"
    p1.font.size = Pt(26)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_LIGHT
    p1.space_after = Pt(12)

    p2 = tf.add_paragraph()
    p2.text = "An Offline AI-Powered Industrial Knowledge Management and Troubleshooting Assistant Using Retrieval-Augmented Generation"
    p2.font.size = Pt(13)
    p2.font.color.rgb = TEXT_MUTED

    # Student & Institutional Meta Table
    tb_meta = s1.shapes.add_textbox(Inches(1.4), Inches(3.9), Inches(10.5), Inches(2.2))
    tf_m = tb_meta.text_frame
    tf_m.word_wrap = True

    pm1 = tf_m.paragraphs[0]
    pm1.text = "Submitted by: Atul Kumar (Roll No. 124ad0020)  |  Course: Industry 4.0 (IND401)"
    pm1.font.size = Pt(12)
    pm1.font.bold = True
    pm1.font.color.rgb = ACCENT_MINT
    pm1.space_after = Pt(5)

    pm_guide = tf_m.add_paragraph()
    pm_guide.text = "Under the Guidance of: Dr. Krishnaiah J (Course Instructor, Industry 4.0)"
    pm_guide.font.size = Pt(12)
    pm_guide.font.bold = True
    pm_guide.font.color.rgb = ACCENT_BLUE
    pm_guide.space_after = Pt(6)

    pm2 = tf_m.add_paragraph()
    pm2.text = "Department of Computer Science and Engineering"
    pm2.font.size = Pt(11)
    pm2.font.color.rgb = TEXT_LIGHT
    pm2.space_after = Pt(4)

    pm3 = tf_m.add_paragraph()
    pm3.text = "Indian Institute of Information Technology, Design and Manufacturing, Kurnool (IIITDM Kurnool)"
    pm3.font.size = Pt(12)
    pm3.font.bold = True
    pm3.font.color.rgb = TEXT_LIGHT

    # Speaker Notes
    s1.notes_slide.notes_text_frame.text = (
        "Good morning respected evaluators, Dr. Krishnaiah J, and faculty. Today I present my Industry 4.0 individual project: "
        "PlantSathi AI, an on-premises, privacy-first knowledge copilot engineered to solve technical documentation friction, "
        "regional language barriers, and generative hallucinations in heavy manufacturing and processing plants."
    )

    # ==========================================
    # SLIDE 2: INTRODUCTION TO INDUSTRY 4.0
    # ==========================================
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_background(s2)
    add_header(s2, "Introduction to Industry 4.0 & Industrial Knowledge", "Background & Context")

    # 3 Columns
    add_card(s2, Inches(0.8), Inches(1.5), Inches(3.6), Inches(5.2), "The 4th Industrial Revolution")
    tb2_1 = s2.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(3.2), Inches(4.3))
    tf2_1 = tb2_1.text_frame
    tf2_1.word_wrap = True
    tf2_1.paragraphs[0].text = (
        "• Convergence of Cyber-Physical Systems (CPS), IoT sensors, and local artificial intelligence.\n\n"
        "• Shift from isolated automation (Industry 3.0) to self-aware, connected, and decision-supported operations.\n\n"
        "• Demand for real-time intelligence at the shop floor and maintenance control level."
    )
    for p in tf2_1.paragraphs:
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_LIGHT

    add_card(s2, Inches(4.8), Inches(1.5), Inches(3.6), Inches(5.2), "The Unstructured Knowledge Gap")
    tb2_2 = s2.shapes.add_textbox(Inches(5.0), Inches(2.1), Inches(3.2), Inches(4.3))
    tf2_2 = tb2_2.text_frame
    tf2_2.word_wrap = True
    tf2_2.paragraphs[0].text = (
        "• While sensor data (SCADA) is digitized, 80%+ of procedural knowledge is trapped in static PDFs.\n\n"
        "• Equipment manuals, Standard Operating Procedures (SOPs), and Lockout/Tagout (LOTO) protocols.\n\n"
        "• Manual search incurs critical downtime during unplanned machine outages."
    )
    for p in tf2_2.paragraphs:
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_LIGHT

    add_card(s2, Inches(8.8), Inches(1.5), Inches(3.6), Inches(5.2), "AI-Driven Transformation")
    tb2_3 = s2.shapes.add_textbox(Inches(9.0), Inches(2.1), Inches(3.2), Inches(4.3))
    tf2_3 = tb2_3.text_frame
    tf2_3.word_wrap = True
    tf2_3.paragraphs[0].text = (
        "• Retrieval-Augmented Generation (RAG) grounds conversational LLMs in verified industrial documents.\n\n"
        "• Air-gapped on-premises inference preserves trade secrets and intellectual property.\n\n"
        "• Multilingual NLP democratizes safety and operational guidance for regional technicians."
    )
    for p in tf2_3.paragraphs:
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_LIGHT

    s2.notes_slide.notes_text_frame.text = (
        "In Industry 4.0, while machines stream IoT telemetry, human technicians remain dependent on static 400-page manuals. "
        "PlantSathi AI bridges this gap by transforming static technical documentation into an offline conversational assistant."
    )

    # ==========================================
    # SLIDE 3: PROBLEM STATEMENT
    # ==========================================
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_background(s3)
    add_header(s3, "Problem Statement: Industrial Bottlenecks", "Operational Challenges")

    problems = [
        ("1. Critical Downtime Friction", "Manual searching through 200–400 page manuals during equipment trips wastes 15–30 minutes, costing thousands of dollars per minute in production loss.", ACCENT_ORANGE),
        ("2. Language & Inclusivity Barriers", "Manuals are written in English; ground technicians in regional industrial hubs (Andhra Pradesh, Telangana) are more comfortable in Telugu or Hindi.", ACCENT_BLUE),
        ("3. Intellectual Property Risk", "Uploading proprietary plant schematics and failure logs to commercial cloud AI (OpenAI, Gemini) violates corporate security and IEC 62443 air-gaps.", ACCENT_ORANGE),
        ("4. Catastrophic Hallucinations", "Generic LLMs hallucinate maintenance advice, bolt torque ratings, or chemical ratios, introducing severe mechanical and human safety hazards.", ACCENT_BLUE),
    ]

    for idx, (p_title, p_desc, border_c) in enumerate(problems):
        row = idx // 2
        col = idx % 2
        x = Inches(0.8 + col * 5.9)
        y = Inches(1.6 + row * 2.6)
        add_card(s3, x, y, Inches(5.6), Inches(2.3), p_title, border_color=border_c)
        tb_p = s3.shapes.add_textbox(x + Inches(0.2), y + Inches(0.55), Inches(5.2), Inches(1.5))
        tf_p = tb_p.text_frame
        tf_p.word_wrap = True
        p = tf_p.paragraphs[0]
        p.text = p_desc
        p.font.size = Pt(11.5)
        p.font.color.rgb = TEXT_LIGHT

    s3.notes_slide.notes_text_frame.text = (
        "Here we articulate the four core challenges: search downtime, language friction, cloud IP leakage risks, "
        "and generative hallucinations that could violate safety protocols like Lockout/Tagout."
    )

    # ==========================================
    # SLIDE 4: EXISTING VS PROPOSED SYSTEM
    # ==========================================
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_background(s4)
    add_header(s4, "Existing Approaches vs. PlantSathi AI", "System Comparison")

    table_shape = s4.shapes.add_table(5, 4, Inches(0.8), Inches(1.6), Inches(11.7), Inches(5.0))
    table = table_shape.table
    table.columns[0].width = Inches(3.2)
    table.columns[1].width = Inches(2.8)
    table.columns[2].width = Inches(2.8)
    table.columns[3].width = Inches(2.9)

    c_headers = ["Feature / Capability", "Physical / PDF Search", "Cloud AI Chatbots", "PlantSathi AI (Proposed)"]
    for idx, h in enumerate(c_headers):
        cell = table.cell(0, idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = CARD_BG
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.bold = True
        p.font.size = Pt(11)
        p.font.color.rgb = ACCENT_BLUE

    comp_rows = [
        ("Query Understanding", "Exact keyword match only (Ctrl+F)", "Semantic comprehension", "Dense semantic understanding (BGE-M3)"),
        ("Page Citation Verifiability", "Manual verification", "Unreliable / Hallucinated", "100% Guaranteed ([Manual, Page X])"),
        ("Data Sovereignty & Air-Gap", "100% On-Premises", "Violated (External Cloud APIs)", "100% Air-Gapped Local Loopback"),
        ("Multilingual Inclusivity", "English Only", "Multilingual (Cloud Dependent)", "Native English, Hindi, Telugu (Offline)"),
    ]

    for r_idx, r_data in enumerate(comp_rows, start=1):
        for c_idx, val in enumerate(r_data):
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_BG if r_idx % 2 == 0 else BG_DARK
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(10.5)
            p.font.color.rgb = TEXT_LIGHT if c_idx < 3 else ACCENT_MINT

    s4.notes_slide.notes_text_frame.text = (
        "This comparison matrix highlights PlantSathi AI's unique positioning: combining the semantic intelligence of LLMs "
        "with the 100% data sovereignty of local air-gapped systems and verifiable page citations."
    )

    # ==========================================
    # SLIDE 5: PROJECT OBJECTIVES
    # ==========================================
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_background(s5)
    add_header(s5, "Project Objectives & Design Mandates", "Design Goals")

    objs = [
        ("1. Zero External Egress", "Bind all AI inference strictly to local loopback (127.0.0.1); eliminate third-party cloud API dependencies completely."),
        ("2. Page-Preserving Provenance", "Guarantee that text chunks never cross physical page boundaries, ensuring 100% deterministic page citations."),
        ("3. Automated Citation Validation", "Implement an active regex and dictionary cross-reference engine to detect and flag fabricated source markers."),
        ("4. Consumer Hardware Compatibility", "Execute stably on consumer workstation hardware (4 GB NVIDIA RTX 3050 VRAM) without VRAM thrashing."),
        ("5. Real-Time Hands-Free Voice", "Implement Google Search–style streaming speech input with live partials, VAD silence detection, and offline TTS."),
    ]

    for idx, (title, desc) in enumerate(objs):
        y = Inches(1.5 + idx * 1.05)
        add_card(s5, Inches(0.8), y, Inches(11.7), Inches(0.95), border_color=CARD_BORDER)
        tb_o = s5.shapes.add_textbox(Inches(1.0), y + Inches(0.1), Inches(11.3), Inches(0.75))
        tf_o = tb_o.text_frame
        tf_o.word_wrap = True
        p = tf_o.paragraphs[0]
        p.text = title + ": "
        p.font.bold = True
        p.font.size = Pt(12)
        p.font.color.rgb = ACCENT_BLUE
        r = p.add_run()
        r.text = desc
        r.font.bold = False
        r.font.size = Pt(11)
        r.font.color.rgb = TEXT_LIGHT

    # ==========================================
    # SLIDE 6: PROPOSED SOLUTION
    # ==========================================
    s6 = prs.slides.add_slide(blank_layout)
    set_slide_background(s6)
    add_header(s6, "PlantSathi AI: System Overview", "The Proposed Solution")

    add_card(s6, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2), "Key Architectural Innovations")
    tb6_1 = s6.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.2), Inches(4.3))
    tf6_1 = tb6_1.text_frame
    tf6_1.word_wrap = True
    tf6_1.paragraphs[0].text = (
        "• Page-Aware Ingestion: PyMuPDF parses PDFs page-by-page, detecting low-text diagram pages needing OCR.\n\n"
        "• Dense Vector Indexing: BAAI BGE-M3 (1,024-dim dense vectors) persisted in ChromaDB HNSW cosine index.\n\n"
        "• Grounded Local LLM: Qwen3:4b-instruct running locally via Ollama with strict industrial safety prompts.\n\n"
        "• Citation Validator: Cross-references source IDs, formats [Manual, Page X] badges, and blocks hallucinations.\n\n"
        "• Real-Time Voice: Faster-whisper streaming STT on CPU int8 + Windows native SAPI5 speech synthesis."
    )
    for p in tf6_1.paragraphs:
        p.font.size = Pt(11.5)
        p.font.color.rgb = TEXT_LIGHT

    add_card(s6, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), "Target Industrial Users")
    tb6_2 = s6.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.3))
    tf6_2 = tb6_2.text_frame
    tf6_2.word_wrap = True
    tf6_2.paragraphs[0].text = (
        "🏭 Maintenance Technicians:\nInstant diagnosis of error codes, bearing lubrication specs, and valve alignments.\n\n"
        "⚡ Plant Safety Officers:\nLockout/Tagout (LOTO) isolation sequences and electrical breaker lockout verification.\n\n"
        "⚙️ Control Room Operators:\nFast lookup of operating limits, pressure thresholds, and shutdown sequences.\n\n"
        "🌐 Regional Factory Technicians:\nQuerying complex technical English manuals in fluent Hindi or Telugu."
    )
    for p in tf6_2.paragraphs:
        p.font.size = Pt(11.5)
        p.font.color.rgb = TEXT_LIGHT

    # ==========================================
    # SLIDE 7: SYSTEM ARCHITECTURE
    # ==========================================
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_background(s7)
    add_header(s7, "End-to-End System Architecture", "Technical Architecture")

    # Pipeline Diagram Card
    add_card(s7, Inches(0.8), Inches(1.5), Inches(11.7), Inches(5.2), "Decoupled Subsystem Architecture & Data Flow")
    tb7 = s7.shapes.add_textbox(Inches(1.1), Inches(2.0), Inches(11.1), Inches(4.5))
    tf7 = tb7.text_frame
    tf7.word_wrap = True
    
    arch_steps = [
        "1. Ingestion Engine: PyMuPDF extracts text page-by-page. Chunker creates ~800 char segments strictly bound within physical page boundaries.",
        "2. Embedding Service: Local BAAI BGE-M3 (via Ollama) generates 1,024-dimensional dense vectors.",
        "3. Vector Database: ChromaDB persistent HNSW store indexes vectors using cosine distance; SQLite records metadata and query telemetry.",
        "4. Semantic Retriever: Computes cosine similarity, filters low-relevance noise, and formats passages with internal tags [S1], [S2].",
        "5. Grounded Prompt Engine: Constructs safety-first system instruction requiring LOTO adherence, mandatory citations, and explicit abstention.",
        "6. Local Generation: Qwen3:4b-instruct (Ollama Port 11434) generates answers strictly grounded in retrieved evidence.",
        "7. Citation Verifier: Validates source IDs, flags fabrications, and renders human-readable [Manual, Page X] badges.",
        "8. Voice Streaming Daemon: Async WebSocket server (127.0.0.1:8503) streams 16kHz PCM, runs faster-whisper on CPU, and speaks via SAPI5."
    ]
    for idx, step in enumerate(arch_steps):
        p = tf7.paragraphs[0] if idx == 0 else tf7.add_paragraph()
        p.text = step
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_LIGHT
        p.space_after = Pt(6)

    # ==========================================
    # SLIDE 8: AI & TECHNOLOGY STACK
    # ==========================================
    s8 = prs.slides.add_slide(blank_layout)
    set_slide_background(s8)
    add_header(s8, "AI Models and Technology Stack", "Implementation Stack")

    tech_cards = [
        ("LLM Engine", "Qwen3:4b-instruct", "4B parameters, Q4_K_M quantization (~2.5 GB VRAM). Native multilingual support (EN, HI, TE).", ACCENT_BLUE),
        ("Embedding Model", "BAAI BGE-M3", "1,024-dim dense vectors. State-of-the-art retrieval across 100+ languages and technical terms.", ACCENT_MINT),
        ("Vector DB", "ChromaDB", "Embedded serverless HNSW cosine index. Disables telemetry, persists vectors locally on disk.", ACCENT_BLUE),
        ("PDF Extraction", "PyMuPDF (fitz)", "High-speed C-bindings (~35ms/page). Preserves 1-based page numbers and detects OCR needs.", ACCENT_MINT),
        ("Speech STT", "faster-whisper", "CTranslate2 Base/Int8 model executing on CPU. 0 MB GPU VRAM usage; ~200ms streaming updates.", ACCENT_BLUE),
        ("Speech TTS", "Windows SAPI5", "Native Windows speech subsystem. 0 MB VRAM, zero cloud dependency, clear 16-bit PCM audio.", ACCENT_MINT),
    ]

    for idx, (title, tech, desc, border_c) in enumerate(tech_cards):
        row = idx // 3
        col = idx % 3
        x = Inches(0.8 + col * 3.9)
        y = Inches(1.6 + row * 2.6)
        add_card(s8, x, y, Inches(3.7), Inches(2.3), title, border_color=border_c)
        tb_t = s8.shapes.add_textbox(x + Inches(0.2), y + Inches(0.55), Inches(3.3), Inches(1.5))
        tf_t = tb_t.text_frame
        tf_t.word_wrap = True
        p1 = tf_t.paragraphs[0]
        p1.text = tech
        p1.font.bold = True
        p1.font.size = Pt(12)
        p1.font.color.rgb = TEXT_LIGHT
        p1.space_after = Pt(4)
        p2 = tf_t.add_paragraph()
        p2.text = desc
        p2.font.size = Pt(10)
        p2.font.color.rgb = TEXT_MUTED

    # ==========================================
    # SLIDE 9: GROUNDED RAG WORKFLOW
    # ==========================================
    s9 = prs.slides.add_slide(blank_layout)
    set_slide_background(s9)
    add_header(s9, "Grounded RAG & Citation Validation Workflow", "Retrieval & Grounding")

    add_card(s9, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2), "The Non-Negotiable Provenance Rule")
    tb9_1 = s9.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.2), Inches(4.3))
    tf9_1 = tb9_1.text_frame
    tf9_1.word_wrap = True
    tf9_1.paragraphs[0].text = (
        "1. Chunks Never Cross Page Boundaries:\n"
        "Every single chunk belongs to exactly one physical page in the PDF manual.\n\n"
        "2. Deterministic Source Tagging:\n"
        "Retrieved chunks are passed as [S1], [S2] with physical metadata attached.\n\n"
        "3. System Prompt Guardrails:\n"
        "The model is commanded never to override SOPs and to cite [S1] for all factual claims.\n\n"
        "4. Explicit Out-of-Domain Abstention:\n"
        "If evidence is absent, the model strictly outputs: 'The requested information is not available in the indexed knowledge base.'"
    )
    for p in tf9_1.paragraphs:
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_LIGHT

    add_card(s9, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), "Citation Validation & Sanitization Engine")
    tb9_2 = s9.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.3))
    tf9_2 = tb9_2.text_frame
    tf9_2.word_wrap = True
    tf9_2.paragraphs[0].text = (
        "🔍 Real-Time Citation Cross-Check:\n"
        "• Regex scans output for all \\[S(\\d+)\\] tags.\n"
        "• Valid tags map to: [Document_Name.pdf, Page X].\n"
        "• Hallucinated tags (e.g. invented [S8]) trigger visible warning: 'Source not in retrieved context'.\n\n"
        "📊 Provenance Auditability:\n"
        "• Operators can expand the 'Inspect Retrieved Raw Passages' accordion.\n"
        "• View exact chunk text, page number, and cosine similarity score (e.g. 0.866) before executing repairs."
    )
    for p in tf9_2.paragraphs:
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_LIGHT

    # ==========================================
    # SLIDE 10: PRIVACY-FIRST ARCHITECTURE
    # ==========================================
    s10 = prs.slides.add_slide(blank_layout)
    set_slide_background(s10)
    add_header(s10, "Privacy-First & Air-Gapped Security Architecture", "Security & Compliance")

    sec_points = [
        ("Loopback IP Enforcement", "All services bind strictly to 127.0.0.1. Attempts to bind or connect to external IPs raise hard SecurityException aborts."),
        ("WebSocket Origin Firewall", "Daemon verifies Origin headers against LOCAL_ORIGINS regex, rejecting cross-origin requests from external web pages."),
        ("Path Traversal Protection", "Uploaded filenames are sanitized, stripping directory traversal sequences (../, ..\\) and null bytes."),
        ("Prompt Injection Neutralization", "Uploaded PDFs are scanned; untrusted context sanitization strips system prompt override instructions."),
        ("Zero Cloud Egress Guarantee", "100% offline local inference: zero telemetry, zero cloud STT/TTS, zero prompt transmission outside workstation."),
    ]

    for idx, (title, desc) in enumerate(sec_points):
        y = Inches(1.5 + idx * 1.05)
        add_card(s10, Inches(0.8), y, Inches(11.7), Inches(0.95), border_color=CARD_BORDER)
        tb_s = s10.shapes.add_textbox(Inches(1.0), y + Inches(0.1), Inches(11.3), Inches(0.75))
        tf_s = tb_s.text_frame
        tf_s.word_wrap = True
        p = tf_s.paragraphs[0]
        p.text = title + ": "
        p.font.bold = True
        p.font.size = Pt(12)
        p.font.color.rgb = ACCENT_MINT
        r = p.add_run()
        r.text = desc
        r.font.bold = False
        r.font.size = Pt(11)
        r.font.color.rgb = TEXT_LIGHT

    # ==========================================
    # SLIDE 11: APPLICATION DEMONSTRATION
    # ==========================================
    s11 = prs.slides.add_slide(blank_layout)
    set_slide_background(s11)
    add_header(s11, "Software Demonstration: Genuine UI Screenshots", "Application Demonstration")

    # 2 Screenshots side-by-side
    img1_path = SCREENSHOTS_DIR / "01_dashboard.png"
    img2_path = SCREENSHOTS_DIR / "02_ask_plantsathi.png"

    if img1_path.exists():
        s11.shapes.add_picture(str(img1_path), Inches(0.8), Inches(1.6), Inches(5.6), Inches(4.2))
        tb_c1 = s11.shapes.add_textbox(Inches(0.8), Inches(5.9), Inches(5.6), Inches(0.6))
        tb_c1.text_frame.word_wrap = True
        p1 = tb_c1.text_frame.paragraphs[0]
        p1.text = "Figure 1: KPI Dashboard (Live documents, chunks, and telemetry)"
        p1.font.size = Pt(9.5)
        p1.font.bold = True
        p1.font.color.rgb = TEXT_MUTED

    if img2_path.exists():
        s11.shapes.add_picture(str(img2_path), Inches(6.8), Inches(1.6), Inches(5.7), Inches(4.2))
        tb_c2 = s11.shapes.add_textbox(Inches(6.8), Inches(5.9), Inches(5.7), Inches(0.6))
        tb_c2.text_frame.word_wrap = True
        p2 = tb_c2.text_frame.paragraphs[0]
        p2.text = "Figure 2: Grounded RAG with Verified Page Citations ([Page 3, 86.6%])"
        p2.font.size = Pt(9.5)
        p2.font.bold = True
        p2.font.color.rgb = TEXT_MUTED

    # ==========================================
    # SLIDE 12: MULTILINGUAL & VOICE CAPABILITIES
    # ==========================================
    s12 = prs.slides.add_slide(blank_layout)
    set_slide_background(s12)
    add_header(s12, "Multilingual & Real-Time Voice Copilot", "Voice & Language")

    img_v_path = SCREENSHOTS_DIR / "05_voice_copilot.png"
    if img_v_path.exists():
        s12.shapes.add_picture(str(img_v_path), Inches(0.8), Inches(1.6), Inches(5.6), Inches(4.3))
        tb_cv = s12.shapes.add_textbox(Inches(0.8), Inches(6.0), Inches(5.6), Inches(0.6))
        tb_cv.text_frame.word_wrap = True
        pv = tb_cv.text_frame.paragraphs[0]
        pv.text = "Figure 3: Real-Time Streaming Voice Copilot Console"
        pv.font.size = Pt(9.5)
        pv.font.bold = True
        pv.font.color.rgb = TEXT_MUTED

    add_card(s12, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), "Voice Architecture Highlights")
    tb12 = s12.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.3))
    tf12 = tb12.text_frame
    tf12.word_wrap = True
    tf12.paragraphs[0].text = (
        "🎙️ Real-Time Google Search–Style Streaming:\n"
        "• Web Audio API streams 16kHz PCM chunks over ws://127.0.0.1:8503.\n"
        "• Live partial transcription appears incrementally while speaking.\n"
        "• Token-based n-gram deduplication prevents word stutter.\n\n"
        "⏱️ Voice Activity & Silence Detection (VAD):\n"
        "• RMS volume energy tracker detects speech vs silence.\n"
        "• ~1.2s silence timeout triggers auto-finalization.\n\n"
        "🔊 Hands-Free Spoken Feedback & Continuous Loop:\n"
        "• Windows SAPI5 synthesizes grounded answer aloud.\n"
        "• Mutes microphone during playback to prevent acoustic feedback loops."
    )
    for p in tf12.paragraphs:
        p.font.size = Pt(10.5)
        p.font.color.rgb = TEXT_LIGHT

    # ==========================================
    # SLIDE 13: TESTING & EMPIRICAL RESULTS
    # ==========================================
    s13 = prs.slides.add_slide(blank_layout)
    set_slide_background(s13)
    add_header(s13, "Testing, Verification & Measured Benchmarks", "Empirical Evaluation")

    add_card(s13, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2), "58 Automated Tests: 100% Pass Rate")
    tb13_1 = s13.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.2), Inches(4.3))
    tf13_1 = tb13_1.text_frame
    tf13_1.word_wrap = True
    tf13_1.paragraphs[0].text = (
        "Executed via PyTest in Dedicated Virtual Environment:\n"
        "& \".\\.venv\\Scripts\\python.exe\" -m pytest -v\n\n"
        "• test_chunking.py: 2 / 2 PASSED (Provenance preservation)\n"
        "• test_embeddings.py: 3 / 3 PASSED (1024-dim integrity)\n"
        "• test_ollama.py: 5 / 5 PASSED (Local Qwen3 & BGE-M3)\n"
        "• test_pdf_loader.py: 3 / 3 PASSED (PyMuPDF & OCR flags)\n"
        "• test_rag.py: 4 / 4 PASSED (Grounding & abstention)\n"
        "• test_regression.py: 6 / 6 PASSED (Cross-document isolation)\n"
        "• test_streaming_voice.py: 13 / 13 PASSED (WebSocket/VAD)\n"
        "• test_voice.py: 18 / 18 PASSED (Audio validation & SAPI5)\n\n"
        "TOTAL: 58 / 58 PASSED in 244.58s (100% Pass Rate)"
    )
    for p in tf13_1.paragraphs:
        p.font.size = Pt(9.5)
        p.font.color.rgb = TEXT_LIGHT

    add_card(s13, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), "Empirically Measured Benchmarks")
    tb13_2 = s13.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.3))
    tf13_2 = tb13_2.text_frame
    tf13_2.word_wrap = True
    tf13_2.paragraphs[0].text = (
        "Newly Measured on Local Workstation Hardware (RTX 3050):\n\n"
        "📊 Mean Recall@1: 0.800 (80.0%)\n"
        "4 of 5 in-domain queries retrieved exact target page at Rank 1.\n\n"
        "📊 Mean Recall@3: 1.000 (100.0%)\n"
        "100% of queries contained ground-truth evidence in top-3.\n\n"
        "📊 Mean Reciprocal Rank (MRR): 0.900\n"
        "Optimal retrieval ranking across technical & safety queries.\n\n"
        "📊 Citation Validity & Abstention: 100%\n"
        "All citations verified; out-of-domain queries refused cleanly.\n\n"
        "⏱️ Average End-to-End Latency: ~31.7s\n"
        "Includes Qwen3 4B inference & GPU weight swapping on 4GB VRAM."
    )
    for p in tf13_2.paragraphs:
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_LIGHT

    # ==========================================
    # SLIDE 14: ADVANTAGES & LIMITATIONS
    # ==========================================
    s14 = prs.slides.add_slide(blank_layout)
    set_slide_background(s14)
    add_header(s14, "System Advantages & Engineering Limitations", "Critical Analysis")

    add_card(s14, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2), "Key System Advantages")
    tb14_1 = s14.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.2), Inches(4.3))
    tf14_1 = tb14_1.text_frame
    tf14_1.word_wrap = True
    tf14_1.paragraphs[0].text = (
        "✅ 100% Data Sovereignty: Zero cloud egress; protects proprietary industrial schematics and failure logs.\n\n"
        "✅ Verifiable Audit Trail: Every fact cites [Manual, Page X], enabling instant technician verification.\n\n"
        "✅ Zero Cloud OpEx: Runs on existing workstation hardware with zero recurring per-token cloud bills.\n\n"
        "✅ Regional Inclusivity: Preserves Indic Unicode text, empowering Hindi and Telugu technicians.\n\n"
        "✅ Hands-Free Voice: Real-time streaming transcription with feedback-suppressed continuous conversation."
    )
    for p in tf14_1.paragraphs:
        p.font.size = Pt(10.5)
        p.font.color.rgb = TEXT_LIGHT

    add_card(s14, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), "Current Limitations")
    tb14_2 = s14.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.3))
    tf14_2 = tb14_2.text_frame
    tf14_2.word_wrap = True
    tf14_2.paragraphs[0].text = (
        "⚠️ Scanned Schematic OCR: Currently flags pages needing OCR; full optical character recognition planned for Stage 7.\n\n"
        "⚠️ Dense-Only Search: Dense embeddings can occasionally under-rank arbitrary alphanumeric serial codes without BM25.\n\n"
        "⚠️ Regional Voice Synthesis: Windows desktop SAPI5 voices synthesize English speech natively; Indic speech defaults to phonetic approximations.\n\n"
        "⚠️ VRAM Model Swapping Latency: On 4GB VRAM hardware, alternating between BGE-M3 and Qwen3 introduces ~12s model swap overhead."
    )
    for p in tf14_2.paragraphs:
        p.font.size = Pt(10.5)
        p.font.color.rgb = TEXT_LIGHT

    # ==========================================
    # SLIDE 15: FUTURE SCOPE
    # ==========================================
    s15 = prs.slides.add_slide(blank_layout)
    set_slide_background(s15)
    add_header(s15, "Future Scope: Industry 4.0 Deployment Roadmap", "Future Roadmap")

    f_items = [
        ("📷 Multimodal Vision Diagnostics", "Integrate lightweight local vision-language models (Qwen2-VL, Moondream2) to inspect machine nameplates, analog gauges, and mechanical wear."),
        ("🔍 Hybrid Retrieval (BM25 + Dense RRF)", "Combine exact alphanumeric part-number keyword matching with dense BGE-M3 vectors using Reciprocal Rank Fusion."),
        ("⚡ Neural Reranking Engine", "Integrate local cross-encoders (bge-reranker-base) to re-score top-20 candidate chunks into top-3, optimizing context token density."),
        ("🛡️ Enterprise RBAC Security", "Implement departmental clearance and role-based access filtering directly at the vector metadata layer."),
        ("📦 Industrial Edge Packaging", "Package PlantSathi AI for compact embedded edge devices (NVIDIA Jetson Orin Nano 8GB) for direct cabinet mounting inside electrical control rooms."),
    ]

    for idx, (title, desc) in enumerate(f_items):
        y = Inches(1.5 + idx * 1.05)
        add_card(s15, Inches(0.8), y, Inches(11.7), Inches(0.95), border_color=CARD_BORDER)
        tb_f = s15.shapes.add_textbox(Inches(1.0), y + Inches(0.1), Inches(11.3), Inches(0.75))
        tf_f = tb_f.text_frame
        tf_f.word_wrap = True
        p = tf_f.paragraphs[0]
        p.text = title + ": "
        p.font.bold = True
        p.font.size = Pt(12)
        p.font.color.rgb = ACCENT_BLUE
        r = p.add_run()
        r.text = desc
        r.font.bold = False
        r.font.size = Pt(11)
        r.font.color.rgb = TEXT_LIGHT

    # ==========================================
    # SLIDE 16: CONCLUSION & THANK YOU
    # ==========================================
    s16 = prs.slides.add_slide(blank_layout)
    set_slide_background(s16)

    add_card(s16, Inches(1.0), Inches(1.0), Inches(11.333), Inches(5.5), border_color=ACCENT_MINT)

    tb16 = s16.shapes.add_textbox(Inches(1.5), Inches(1.5), Inches(10.3), Inches(4.5))
    tf16 = tb16.text_frame
    tf16.word_wrap = True

    p_c1 = tf16.paragraphs[0]
    p_c1.text = "CONCLUSION & PROJECT SUMMARY"
    p_c1.font.size = Pt(12)
    p_c1.font.bold = True
    p_c1.font.color.rgb = ACCENT_MINT
    p_c1.space_after = Pt(10)

    p_c2 = tf16.add_paragraph()
    p_c2.text = "PlantSathi AI demonstrates that privacy-first, enterprise-grade conversational AI can be reliably deployed on on-premises industrial hardware without cloud APIs."
    p_c2.font.size = Pt(18)
    p_c2.font.bold = True
    p_c2.font.color.rgb = TEXT_LIGHT
    p_c2.space_after = Pt(14)

    p_c3 = tf16.add_paragraph()
    p_c3.text = (
        "• 100% Air-Gapped Local Inference (Qwen3 + BGE-M3 via Ollama on loopback)\n"
        "• 100% Verifiable Page-Level Citations ([Pump P-101 Manual, Page X])\n"
        "• Measured 80% Recall@1, 100% Recall@3, and 0.900 MRR on industrial benchmarks\n"
        "• 58 / 58 Automated Tests Passed (100% Regression Suite Success Rate)\n"
        "• Hands-Free Real-Time Streaming Voice Copilot with Offline SAPI5 Speech"
    )
    p_c3.font.size = Pt(12)
    p_c3.font.color.rgb = TEXT_MUTED
    p_c3.space_after = Pt(20)

    p_c4 = tf16.add_paragraph()
    p_c4.text = "Thank You! Questions & Discussion Welcomed."
    p_c4.font.size = Pt(16)
    p_c4.font.bold = True
    p_c4.font.color.rgb = ACCENT_BLUE

    s16.notes_slide.notes_text_frame.text = (
        "Thank you respected faculty guide Dr. Krishnaiah J and evaluators. In conclusion, PlantSathi AI provides an authentic, "
        "empirically validated, and fully reproducible blueprint for industrial decision-support. "
        "I am ready to demonstrate the live software or answer any technical questions."
    )

    prs.save(str(PPTX_OUTPUT_PATH))
    print(f"Successfully generated {PPTX_OUTPUT_PATH} ({os.path.getsize(PPTX_OUTPUT_PATH):,} bytes)!")

if __name__ == "__main__":
    create_presentation()
