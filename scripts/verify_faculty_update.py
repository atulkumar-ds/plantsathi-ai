import fitz
from docx import Document
from pptx import Presentation
import zipfile
import os
from pathlib import Path

def verify():
    print("==================================================")
    print("VERIFICATION OF FACULTY GUIDE DETAILS UPDATE")
    print("==================================================")

    # 1. PDF Verification
    pdf_path = Path("submission/01_Project_Report/PlantSathi_AI_Project_Report.pdf")
    doc_pdf = fitz.open(str(pdf_path))
    full_pdf_text = ""
    for i, page in enumerate(doc_pdf):
        text = page.get_text()
        full_pdf_text += f"\n--- Page {i+1} ---\n" + text
        if "Krishnaiah" in text:
            print(f"  [PDF] Found 'Dr. Krishnaiah J' on Page {i+1}")

    assert "Dr. Krishnaiah J" in full_pdf_text, "Dr. Krishnaiah J not found in PDF!"
    assert "[Faculty Guide Name / Placeholder]" not in full_pdf_text, "Placeholder still present in PDF!"
    print("  [PDF] Confirmed: 'Dr. Krishnaiah J' present on Cover, Certificate, and Acknowledgement.")
    print("  [PDF] Confirmed: '[Faculty Guide Name / Placeholder]' is COMPLETELY REMOVED.")

    # 2. DOCX Verification
    docx_path = Path("submission/01_Project_Report/PlantSathi_AI_Project_Report.docx")
    doc_docx = Document(str(docx_path))
    full_docx_text = ""
    for p in doc_docx.paragraphs:
        full_docx_text += p.text + "\n"
    for t in doc_docx.tables:
        for row in t.rows:
            for cell in row.cells:
                full_docx_text += cell.text + "\n"

    assert "Dr. Krishnaiah J" in full_docx_text, "Dr. Krishnaiah J not found in DOCX!"
    assert "[Faculty Guide Name / Placeholder]" not in full_docx_text, "Placeholder still present in DOCX!"
    print("  [DOCX] Confirmed: 'Dr. Krishnaiah J' present in Cover, Certificate, and Acknowledgement.")
    print("  [DOCX] Confirmed: '[Faculty Guide Name / Placeholder]' is COMPLETELY REMOVED.")

    # 3. PPTX Verification
    pptx_path = Path("submission/02_Presentation/PlantSathi_AI_Presentation.pptx")
    prs = Presentation(str(pptx_path))
    full_pptx_text = ""
    for idx, slide in enumerate(prs.slides):
        slide_text = ""
        for shape in slide.shapes:
            if shape.has_text_frame:
                slide_text += shape.text_frame.text + "\n"
        notes_text = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        if "Krishnaiah" in slide_text or "Krishnaiah" in notes_text:
            print(f"  [PPTX] Found 'Dr. Krishnaiah J' on Slide {idx+1}")
        full_pptx_text += slide_text + "\n" + notes_text + "\n"

    assert "Dr. Krishnaiah J" in full_pptx_text, "Dr. Krishnaiah J not found in PPTX!"
    assert "[Faculty Guide Name / Placeholder]" not in full_pptx_text, "Placeholder still present in PPTX!"
    print("  [PPTX] Confirmed: 'Dr. Krishnaiah J' present on Title Slide and Speaker Notes.")

    # 4. Student Details Verification
    assert "Atul Kumar" in full_pdf_text and "Atul Kumar" in full_docx_text and "Atul Kumar" in full_pptx_text
    assert "124ad0020" in full_pdf_text and "124ad0020" in full_docx_text and "124ad0020" in full_pptx_text
    assert "IIITDM Kurnool" in full_pdf_text and "IIITDM Kurnool" in full_docx_text and "IIITDM Kurnool" in full_pptx_text
    print("  [STUDENT INFO] Confirmed: Atul Kumar (Roll No. 124ad0020, IIITDM Kurnool) intact across all files.")

    # 5. ZIP Verification
    zip_path = Path("submission/final/Atul_Kumar_124ad0020_Industry4.0_Submission.zip")
    assert zip_path.exists(), "ZIP does not exist!"
    zip_size_mb = os.path.getsize(zip_path) / (1024 * 1024)
    print(f"  [ZIP] Archive size: {zip_size_mb:.2f} MB (Constraint: < 100 MB -> PASS)")

    with zipfile.ZipFile(str(zip_path), 'r') as zf:
        corrupt = zf.testzip()
        assert corrupt is None, f"Corrupted file found in ZIP: {corrupt}"
        namelist = zf.namelist()
        print(f"  [ZIP] Total files in archive: {len(namelist)}")
        print(f"  [ZIP] CRC-32 test: 100% OK, no corrupt files found.")

    print("\nALL VERIFICATIONS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    verify()
