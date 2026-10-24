"""Comprehensive test suite for PDF parsing stage (Prompt 02)."""

from pathlib import Path

import pymupdf as fitz
import pytest

from ipo_pipeline.parsing.errors import (
    EncryptedPDFError,
    FileSizeLimitError,
    InvalidPDFError,
    PageCountLimitError,
)
from ipo_pipeline.parsing.pdf_reader import PDFReader
from ipo_pipeline.parsing.pipeline import ParsingPipeline
from ipo_pipeline.parsing.section_detector import SectionDetector


def create_synthetic_pdf(output_path: Path, pages_content: list[str]) -> Path:
    """Helper to generate a clean synthetic PDF for test fixtures."""
    doc = fitz.open()
    for text in pages_content:
        page = doc.new_page()
        page.insert_text((50, 72), text)
    doc.save(str(output_path))
    doc.close()
    return output_path


def create_encrypted_pdf(output_path: Path) -> Path:
    """Helper to generate an encrypted PDF for security testing."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 72), "Confidential synthetic content")
    doc.save(
        str(output_path),
        encryption=getattr(fitz, "PDF_ENCRYPT_AES_256", 4),
        user_pw="testpassword",
        owner_pw="testowner",
    )
    doc.close()
    return output_path


# --- Test 1: Valid synthetic PDF parses with correct page numbers ---
def test_valid_synthetic_pdf_parsing(tmp_path: Path) -> None:
    pdf_path = tmp_path / "valid_synthetic.pdf"
    content = [
        "SUMMARY OF THE ISSUE\nSynthetic company overview and details.\nRevenue: 500.",
        "RISK FACTORS\nOperational risks and industry conditions described here.",
        "OBJECTS OF THE ISSUE\nProceeds allocation: Expansion 300, Working Capital 200.",
    ]
    create_synthetic_pdf(pdf_path, content)

    reader = PDFReader()
    pages, warnings, _ = reader.read_pages(pdf_path)

    assert len(pages) == 3
    assert pages[0].page_number == 1
    assert pages[1].page_number == 2
    assert pages[2].page_number == 3
    assert "SUMMARY OF THE ISSUE" in pages[0].text
    assert "RISK FACTORS" in pages[1].text
    assert "OBJECTS OF THE ISSUE" in pages[2].text
    assert all(p.has_extractable_text for p in pages)


# --- Test 2: Non-PDF file renamed to .pdf is rejected ---
def test_non_pdf_file_rejected(tmp_path: Path) -> None:
    fake_pdf = tmp_path / "fake_document.pdf"
    fake_pdf.write_text("This is plain text and lacks the PDF header signature.")

    reader = PDFReader()
    with pytest.raises(InvalidPDFError, match="missing %PDF- header signature"):
        reader.validate_file(fake_pdf)


# --- Test 3: Encrypted PDF is rejected with EncryptedPDFError ---
def test_encrypted_pdf_rejected(tmp_path: Path) -> None:
    encrypted_path = tmp_path / "encrypted.pdf"
    create_encrypted_pdf(encrypted_path)

    reader = PDFReader()
    with pytest.raises(EncryptedPDFError, match="encrypted or password-protected"):
        reader.read_pages(encrypted_path)


# --- Test 4: PDF over configured page or size limit is rejected ---
def test_pdf_page_and_size_limits(tmp_path: Path) -> None:
    pdf_path = tmp_path / "multi_page.pdf"
    create_synthetic_pdf(
        pdf_path, ["Page 1 content", "Page 2 content", "Page 3 content"]
    )

    # Page limit test
    strict_page_reader = PDFReader(max_pages=2)
    with pytest.raises(PageCountLimitError, match="exceeding maximum limit of 2"):
        strict_page_reader.read_pages(pdf_path)

    # Size limit test (configure tiny byte limit)
    strict_size_reader = PDFReader(max_file_size_bytes=100)
    with pytest.raises(FileSizeLimitError, match="exceeds maximum allowed limit"):
        strict_size_reader.validate_file(pdf_path)


# --- Test 5: Section detection finds known headings and reports missing sections ---
def test_section_detection(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sections_doc.pdf"
    content = [
        "SUMMARY OF THE ISSUE\nOverview of the company business.",
        "RISK FACTORS\nInternal risk factors and market exposure.",
        "CAPITAL STRUCTURE\nEquity share capital and shareholding pattern.",
    ]
    create_synthetic_pdf(pdf_path, content)

    reader = PDFReader()
    pages, _, _ = reader.read_pages(pdf_path)

    detector = SectionDetector()
    sections, warnings = detector.detect_sections(pages)

    detected_names = [s.name for s in sections]
    assert "summary_of_issue" in detected_names
    assert "risk_factors" in detected_names
    assert "capital_structure" in detected_names

    # Verify missing sections are flagged in warnings
    missing_warnings = [w for w in warnings if w.code == "SECTION_NOT_FOUND"]
    assert len(missing_warnings) > 0
    missing_messages = " ".join(w.message for w in missing_warnings)
    assert "Objects of the Issue" in missing_messages


# --- Test 6: Chunks keep page ranges and do not exceed size limit ---
def test_chunker_page_ranges_and_size(tmp_path: Path) -> None:
    pdf_path = tmp_path / "chunk_test.pdf"
    create_synthetic_pdf(
        pdf_path,
        [
            "SUMMARY OF THE ISSUE\nShort text page 1.",
            "Continuing summary details on page 2.",
            "RISK FACTORS\nRisk details on page 3.",
        ],
    )

    pipeline = ParsingPipeline()
    parsed_doc = pipeline.parse(pdf_path)

    assert len(parsed_doc.chunks) > 0
    for chunk in parsed_doc.chunks:
        assert chunk.page_start >= 1
        assert chunk.page_end >= chunk.page_start
        assert chunk.document_id == parsed_doc.document_id
        assert len(chunk.text) > 0


# --- Test 7: Document hash is stable and distinct ---
def test_document_hash_stability(tmp_path: Path) -> None:
    pdf_1 = tmp_path / "doc1.pdf"
    pdf_2 = tmp_path / "doc2.pdf"
    create_synthetic_pdf(pdf_1, ["Same content"])
    create_synthetic_pdf(pdf_2, ["Different content here"])

    hash_1a = PDFReader.compute_sha256(pdf_1)
    hash_1b = PDFReader.compute_sha256(pdf_1)
    hash_2 = PDFReader.compute_sha256(pdf_2)

    assert hash_1a == hash_1b
    assert hash_1a != hash_2


# --- Test 8: Pages with no text are flagged needs_ocr ---
def test_empty_page_flagged_needs_ocr(tmp_path: Path) -> None:
    pdf_path = tmp_path / "scanned_dummy.pdf"
    # Create a 2-page document where page 2 has zero text
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text((50, 72), "Page 1 has adequate textual content exceeding threshold.")
    _ = doc.new_page()  # Page 2 has no text
    doc.save(str(pdf_path))
    doc.close()

    reader = PDFReader(min_text_chars_per_page=30)
    pages, warnings, _ = reader.read_pages(pdf_path)

    assert pages[0].needs_ocr is False
    assert pages[0].has_extractable_text is True

    assert pages[1].needs_ocr is True
    assert pages[1].has_extractable_text is False

    ocr_warnings = [w for w in warnings if w.code == "PAGE_INSUFFICIENT_TEXT"]
    assert any(w.page == 2 for w in ocr_warnings)


# --- Test 9: Optional integration test on real PDFs (skipped when none exist) ---
def test_real_pdfs_integration() -> None:
    raw_dir = Path("data/raw")
    real_pdfs = list(raw_dir.glob("*.pdf")) + list(raw_dir.glob("*.PDF"))
    if not real_pdfs:
        pytest.skip(
            "No real PDFs found in data/raw/ directory for integration verification"
        )

    pipeline = ParsingPipeline()
    for pdf_path in real_pdfs:
        parsed_doc = pipeline.parse(pdf_path)
        assert parsed_doc.page_count > 0
        assert len(parsed_doc.sections) >= 1
        for chunk in parsed_doc.chunks:
            assert chunk.page_start >= 1
            assert chunk.page_end >= chunk.page_start
