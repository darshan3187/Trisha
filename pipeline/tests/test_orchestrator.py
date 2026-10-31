"""Integration test for full end-to-end pipeline orchestrator (Prompt 05)."""

from pathlib import Path

import pymupdf as fitz

from ipo_pipeline.llm.mock_provider import MockLLMProvider
from ipo_pipeline.run import run_pipeline


def _create_synthetic_prospectus(output_path: Path) -> Path:
    """Create a minimal synthetic offer document with financial statements and risk factors."""
    doc = fitz.open()

    p1 = doc.new_page()
    p1.insert_text(
        (50, 72),
        "SUMMARY OF THE OFFER\n"
        "Company Name: TechNova Solutions Limited\n"
        "Document Type: RHP\n"
        "Issue Size: 1000 Crore INR\n"
        "Fresh Issue: 800 Crore INR\n"
        "Offer for Sale: 200 Crore INR\n"
        "Face Value: Rs 10 per Equity Share\n"
        "Price Band: Rs 475 to Rs 500 per Equity Share\n",
    )

    p2 = doc.new_page()
    p2.insert_text(
        (50, 72),
        "SUMMARY FINANCIAL INFORMATION\n"
        "Period: FY2024\n"
        "Revenue from Operations: 2500 Crore INR\n"
        "Profit After Tax: 300 Crore INR\n"
        "Net Worth: 1500 Crore INR\n"
        "Total Borrowings: 500 Crore INR\n"
        "Diluted EPS: Rs 20.00\n"
        "NAV per Share: Rs 80.00\n"
        "Cash Flow from Operations: 350 Crore INR\n",
    )

    p3 = doc.new_page()
    p3.insert_text(
        (50, 72),
        "OBJECTS OF THE ISSUE\n"
        "Capex for Cloud Infrastructure: 600 Crore INR\n"
        "General Corporate Purposes: 150 Crore INR\n",
    )

    p4 = doc.new_page()
    p4.insert_text(
        (50, 72),
        "RISK FACTORS\n"
        "1. Heavy reliance on top customer accounts in the telecommunications sector.\n"
        "2. Fluctuations in exchange rates may affect foreign revenues.\n",
    )

    doc.save(str(output_path))
    doc.close()
    return output_path


def test_full_pipeline_orchestration(tmp_path: Path) -> None:
    pdf_path = tmp_path / "technova_ipo.pdf"
    _create_synthetic_prospectus(pdf_path)

    data_dir = tmp_path / "extracted_data"
    mock_provider = MockLLMProvider()

    # Run complete pipeline
    report = run_pipeline(
        pdf_path=pdf_path,
        data_dir=data_dir,
        scoring_mode="full",
        provider=mock_provider,
    )

    assert "document" in report
    assert "validation" in report
    assert "metrics" in report
    assert "red_flags" in report
    assert "llm_review" in report
    assert "scorecard" in report
    assert "provenance" in report
    assert "disclaimer" in report

    doc_id = report["document"]["document_id"]
    output_dir = data_dir / doc_id

    # Verify all artifacts written
    assert (output_dir / "parsed.json").exists()
    assert (output_dir / "extraction.json").exists()
    assert (output_dir / "validation.json").exists()
    assert (output_dir / "metrics.json").exists()
    assert (output_dir / "flags.json").exists()
    assert (output_dir / "llm_review.json").exists()
    assert (output_dir / "scorecard.json").exists()
    assert (output_dir / "report.json").exists()

    # Re-run single stage: flags
    stage_res = run_pipeline(
        pdf_path=pdf_path,
        data_dir=data_dir,
        stage="flags",
        force=True,
    )
    assert stage_res["stage"] == "flags"
