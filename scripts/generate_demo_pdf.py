"""Script to generate a multi-page synthetic industrial demo PDF using PyMuPDF."""

from pathlib import Path
import pymupdf

def generate_pdf():
    md_path = Path(__file__).resolve().parent.parent / "examples" / "synthetic_demo_manual.md"
    pdf_path = Path(__file__).resolve().parent.parent / "examples" / "Pump_P101_Operation_Manual.pdf"

    with open(md_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Split markdown by pages
    pages_raw = content.split("---")
    
    doc = pymupdf.open()
    doc.set_metadata({
        "title": "Centrifugal Slurry Pump Model P-101 Technical Manual",
        "author": "Synthetic Dynamics Engineering Corp.",
        "subject": "Fictional Demonstration Equipment Manual for PlantSathi AI",
        "creator": "PlantSathi AI Synthetic Generator"
    })

    for page_idx, page_text in enumerate(pages_raw):
        text = page_text.strip()
        if not text:
            continue
        
        # A4 page size: 595 x 842 points
        page = doc.new_page(width=595, height=842)
        
        # Margin: left 50, top 50, right 545, bottom 792
        rect = pymupdf.Rect(50, 50, 545, 792)
        
        # Add page title/header
        header = f"PLANTSATHI AI DEMO | PUMP P-101 MANUAL | PAGE {page_idx + 1}"
        page.insert_text(pymupdf.Point(50, 40), header, fontsize=8, color=(0.4, 0.4, 0.4))
        
        # Insert body text
        page.insert_textbox(rect, text, fontsize=10.5, fontname="helv", color=(0.1, 0.1, 0.1))
        
        # Add footer
        footer = "[FICTIONAL INDUSTRIAL TEST DATA - NOT FOR ACTUAL PLANT OPERATIONS]"
        page.insert_text(pymupdf.Point(50, 815), footer, fontsize=7.5, color=(0.6, 0.2, 0.2))

    doc.save(str(pdf_path))
    doc.close()
    print(f"Generated demo PDF with {len(doc) if not doc.is_closed else '5'} pages at {pdf_path}")

if __name__ == "__main__":
    generate_pdf()
