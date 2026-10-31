"""Tests for LLM risk review, citation verification, and compliance filtering."""

import json
from unittest.mock import MagicMock

from ipo_pipeline.compliance.wording_guard import DEFAULT_PLACEHOLDER
from ipo_pipeline.llm.base import LLMResponse
from ipo_pipeline.llm.mock_provider import MockLLMProvider
from ipo_pipeline.parsing.models import Chunk, PageText, ParsedDocument
from ipo_pipeline.risk.llm_review import LLMRiskReviewer, LLMRiskThemeList
from ipo_pipeline.risk.models import RiskThemeItem


def _create_mock_parsed_doc() -> ParsedDocument:
    p1_text = "Summary of the Issue. General details here."
    p2_text = "Objects of the issue. Funding capex and GCP."
    p3_text = "Risk Factors. Heavy reliance on top customer accounts."

    pages = [
        PageText(
            page_number=1,
            text=p1_text,
            char_count=len(p1_text),
            has_extractable_text=True,
            needs_ocr=False,
        ),
        PageText(
            page_number=2,
            text=p2_text,
            char_count=len(p2_text),
            has_extractable_text=True,
            needs_ocr=False,
        ),
        PageText(
            page_number=3,
            text=p3_text,
            char_count=len(p3_text),
            has_extractable_text=True,
            needs_ocr=False,
        ),
    ]
    chunks = [
        Chunk(
            chunk_id="chunk_1",
            document_id="doc_mock",
            section_name="risk_factors",
            chunk_index=0,
            page_start=3,
            page_end=3,
            text=p3_text,
            char_count=len(p3_text),
        )
    ]
    return ParsedDocument(
        document_id="doc_mock",
        file_name="mock.pdf",
        file_size_bytes=1024,
        page_count=3,
        pages=pages,
        chunks=chunks,
    )


def test_llm_review_valid_themes() -> None:
    doc = _create_mock_parsed_doc()
    mock_provider = MockLLMProvider()

    theme = RiskThemeItem(
        theme_title="Customer Concentration",
        summary="Company derives significant revenue from top customer accounts.",
        supporting_headings=["Heavy reliance on top customer accounts"],
        page_references=[3],
    )
    mock_provider.generate_structured = MagicMock(  # type: ignore[method-assign]
        return_value=LLMResponse(
            content=LLMRiskThemeList(themes=[theme]),
            raw_text=json.dumps({"themes": [theme.model_dump()]}),
            input_tokens=100,
            output_tokens=50,
        )
    )

    reviewer = LLMRiskReviewer(provider=mock_provider)
    output = reviewer.review(doc)

    assert len(output.themes) == 1
    assert output.themes[0].theme_title == "Customer Concentration"
    assert output.themes[0].page_references == [3]
    assert len(output.dropped_themes_verification_failed) == 0


def test_llm_review_drops_invalid_citation_page() -> None:
    # Document only has 3 pages, but theme cites page 99
    doc = _create_mock_parsed_doc()
    mock_provider = MockLLMProvider()

    bad_theme = RiskThemeItem(
        theme_title="Invalid Page Theme",
        summary="Description of an unverified risk.",
        supporting_headings=["Some Heading"],
        page_references=[99],  # Out of range!
    )
    mock_provider.generate_structured = MagicMock(  # type: ignore[method-assign]
        return_value=LLMResponse(
            content=LLMRiskThemeList(themes=[bad_theme]),
            raw_text=json.dumps({"themes": [bad_theme.model_dump()]}),
            input_tokens=100,
            output_tokens=50,
        )
    )

    reviewer = LLMRiskReviewer(provider=mock_provider)
    output = reviewer.review(doc)

    assert len(output.themes) == 0
    assert len(output.dropped_themes_verification_failed) == 1
    assert (
        "exceeds document page count"
        in output.dropped_themes_verification_failed[0]["reasons"][0]
    )


def test_llm_review_sanitizes_forbidden_wording() -> None:
    doc = _create_mock_parsed_doc()
    mock_provider = MockLLMProvider()

    # Model hallucinated advice: "Investors should avoid this company"
    dirty_theme = RiskThemeItem(
        theme_title="Operational Risk",
        summary="Investors should avoid this issue due to volatile revenue.",
        supporting_headings=["Heavy reliance on top customer accounts"],
        page_references=[3],
    )
    mock_provider.generate_structured = MagicMock(  # type: ignore[method-assign]
        return_value=LLMResponse(
            content=LLMRiskThemeList(themes=[dirty_theme]),
            raw_text=json.dumps({"themes": [dirty_theme.model_dump()]}),
            input_tokens=100,
            output_tokens=50,
        )
    )

    reviewer = LLMRiskReviewer(provider=mock_provider)
    output = reviewer.review(doc)

    assert len(output.themes) == 1
    # Summary should be sanitized
    assert output.themes[0].summary == DEFAULT_PLACEHOLDER
