"""Tests for PDF loading, text extraction, and page provenance."""

from pathlib import Path
import pytest
from src.ingestion.pdf_loader import PDFLoader, PDFProcessingError
from src.ingestion.text_cleaner import TextCleaner


@pytest.fixture
def demo_pdf_path():
    path = Path(__file__).resolve().parent.parent / "examples" / "Pump_P101_Operation_Manual.pdf"
    assert path.exists(), f"Demo manual not found at {path}"
    return path


def test_pdf_loader_success(demo_pdf_path):
    """Verify clean page-by-page extraction from synthetic manual."""
    extracted = PDFLoader.load_pdf(demo_pdf_path, filename="Pump_P101_Operation_Manual.pdf")

    assert extracted.total_pages == 5
    assert extracted.pages_with_text == 5
    assert extracted.pages_needing_ocr == 0
    assert extracted.total_chars > 1500

    # Verify 1-based page numbering
    for idx, page in enumerate(extracted.pages):
        assert page.page_number == idx + 1
        assert len(page.text) > 50

    # Verify content in specific pages
    assert "P-101" in extracted.pages[0].text
    assert "1450 RPM" in extracted.pages[0].text
    assert "SOP-P101-01" in extracted.pages[1].text
    assert "ISO VG 68" in extracted.pages[2].text
    assert "Fault Code E-101" in extracted.pages[3].text
    assert "LOTO" in extracted.pages[4].text


def test_corrupted_pdf_handling(tmp_path):
    """Verify that corrupted or non-PDF files raise meaningful PDFProcessingError."""
    corrupt_file = tmp_path / "corrupted.pdf"
    corrupt_file.write_bytes(b"%PDF-1.4 garbage binary stream that cannot be parsed \x00\xff")

    with pytest.raises(PDFProcessingError):
        PDFLoader.load_pdf(corrupt_file, filename="corrupted.pdf")


def test_text_cleaner_unicode():
    """Verify that TextCleaner cleans whitespace while preserving Hindi and Telugu scripts."""
    raw_mixed = "  Slurry Pump P-101 \n\n  पंप पी-101   रखरखाव \n\n  పంప్ నిర్వహణ   "
    cleaned = TextCleaner.clean_text(raw_mixed)

    assert "पंप पी-101" in cleaned
    assert "పంప్ నిర్వహణ" in cleaned
    assert "   " not in cleaned
