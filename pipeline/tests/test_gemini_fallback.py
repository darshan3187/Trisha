"""Comprehensive test suite for Gemini 3.6 Flash primary configuration, intelligent fallback, and validation."""

from unittest.mock import MagicMock, patch

import pytest
from pydantic import BaseModel

from ipo_pipeline.extraction.extractor import ExtractionPipeline
from ipo_pipeline.extraction.schema import (
    CompanyBasics,
    ExtractionOutput,
    FinancialsSummary,
    FiscalYearFinancials,
    Sourced,
)
from ipo_pipeline.extraction.validator import validate_extracted_group
from ipo_pipeline.llm.config import LLMConfig
from ipo_pipeline.llm.gemini_provider import GeminiProvider
from ipo_pipeline.llm.mock_provider import MockLLMProvider
from ipo_pipeline.parsing.models import Chunk, PageText, ParsedDocument


class DummyOutputSchema(BaseModel):
    name: str = "Test"
    value: float = 100.0


# -----------------------------------------------------------------------------
# 1. Environment & Configuration Tests
# -----------------------------------------------------------------------------
def test_llm_config_defaults():
    """Verify Gemini 3.6 Flash is the default primary model and 3.5 Flash is fallback."""
    cfg = LLMConfig(api_key="test_key")
    assert cfg.model_name == "gemini-3.6-flash"
    assert cfg.fallback_model_name == "gemini-3.5-flash"
    assert cfg.provider == "gemini"
    assert cfg.max_retries == 3


def test_llm_config_from_env_overrides(monkeypatch):
    """Verify models are centrally configured via environment variables and not hardcoded."""
    monkeypatch.setenv("LLM_MODEL", "custom-primary-model")
    monkeypatch.setenv("LLM_FALLBACK_MODEL", "custom-fallback-model")
    monkeypatch.setenv("LLM_MAX_RETRIES", "5")
    monkeypatch.setenv("LLM_API_KEY", "env_secret_key")

    cfg = LLMConfig.from_env()
    assert cfg.model_name == "custom-primary-model"
    assert cfg.fallback_model_name == "custom-fallback-model"
    assert cfg.max_retries == 5
    assert cfg.api_key == "env_secret_key"


# -----------------------------------------------------------------------------
# 2. Transient Error and Retry-After Detection
# -----------------------------------------------------------------------------
def test_is_transient_error_detection():
    """Verify HTTP 503, 429, 500, 502, 504 are transient, while 401, 403, 400 are non-transient."""
    provider = GeminiProvider(LLMConfig(api_key="dummy"))

    # Transient errors
    class MockHttpError(Exception):
        def __init__(self, code, msg, headers=None, details=None):
            super().__init__(msg)
            self.code = code
            self.response = MagicMock()
            self.response.headers = headers or {}
            self.details = details or []

    # 503 Service Unavailable
    err_503 = MockHttpError(503, "503 Service Unavailable")
    is_trans, retry_after = provider._is_transient_error(err_503)
    assert is_trans is True

    # 429 Rate Limit with Retry-After header
    err_429 = MockHttpError(
        429, "429 Resource Exhausted", headers={"Retry-After": "4.5"}
    )
    is_trans, retry_after = provider._is_transient_error(err_429)
    assert is_trans is True
    assert retry_after == 4.5

    # 429 with Google RPC retryDelay in details
    err_rpc = MockHttpError(
        429,
        "Resource Exhausted",
        details=[
            {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "12s"}
        ],
    )
    is_trans, retry_after = provider._is_transient_error(err_rpc)
    assert is_trans is True
    assert retry_after == 12.0

    # 500, 502, 504
    for code in [500, 502, 504]:
        err = MockHttpError(code, f"HTTP {code} Gateway error")
        is_trans, _ = provider._is_transient_error(err)
        assert is_trans is True

    # Non-transient errors: 401 Unauthorized
    err_401 = MockHttpError(401, "401 Unauthorized: Invalid API key")
    is_trans, _ = provider._is_transient_error(err_401)
    assert is_trans is False

    # Non-transient errors: 403 Permission Denied
    err_403 = MockHttpError(403, "403 Forbidden: Permission Denied")
    is_trans, _ = provider._is_transient_error(err_403)
    assert is_trans is False

    # Non-transient errors: 400 Bad Request
    err_400 = MockHttpError(400, "400 Bad Request: Malformed JSON argument")
    is_trans, _ = provider._is_transient_error(err_400)
    assert is_trans is False

    # Daily quota exceeded
    err_daily = Exception(
        "Generate content requests per day limit exceeded on Free Tier."
    )
    is_trans, _ = provider._is_transient_error(err_daily)
    assert is_trans is False


# -----------------------------------------------------------------------------
# 3. Intelligent Fallback Workflow
# -----------------------------------------------------------------------------
def test_fallback_activated_on_transient_failure():
    """Verify that when Gemini 3.6 Flash exhausts retries on HTTP 503, Gemini 3.5 Flash is invoked."""
    config = LLMConfig(
        api_key="mock_key",
        model_name="gemini-3.6-flash",
        fallback_model_name="gemini-3.5-flash",
        max_retries=2,
        base_retry_delay=0.01,
    )
    provider = GeminiProvider(config)

    mock_client = MagicMock()

    class Error503(Exception):
        code = 503

    def mock_generate_content(model, *_args, **_kwargs):
        if model == "gemini-3.6-flash":
            raise Error503("HTTP 503 Service Unavailable on primary")
        elif model == "gemini-3.5-flash":
            resp = MagicMock()
            resp.text = '{"name": "Apex Logistics", "value": 450.0}'
            resp.usage_metadata = MagicMock(
                prompt_token_count=100, candidates_token_count=40
            )
            return resp
        raise RuntimeError(f"Unexpected model: {model}")

    mock_client.models.generate_content.side_effect = mock_generate_content

    with patch("google.genai.Client", return_value=mock_client), patch("time.sleep"):
        response = provider.generate_structured(
            prompt="Extract basics",
            input_text="Apex Logistics revenue 450",
            response_model=DummyOutputSchema,
        )

    assert response.was_fallback is True
    assert response.model_name == "gemini-3.5-flash"
    assert (
        "primary model 'gemini-3.6-flash' exhausted retries"
        in (response.fallback_reason or "").lower()
    )
    assert response.content.name == "Apex Logistics"
    assert response.content.value == 450.0


def test_no_fallback_on_auth_or_invalid_request():
    """Verify that non-transient errors (401/403/400) do NOT trigger fallback to 3.5 Flash."""
    config = LLMConfig(
        api_key="invalid_key",
        model_name="gemini-3.6-flash",
        fallback_model_name="gemini-3.5-flash",
        max_retries=3,
    )
    provider = GeminiProvider(config)
    mock_client = MagicMock()

    class Error401(Exception):
        code = 401

    mock_client.models.generate_content.side_effect = Error401(
        "401 Unauthorized API key"
    )

    with (
        patch("google.genai.Client", return_value=mock_client),
        pytest.raises(Error401),
    ):
        provider.generate_structured(
            prompt="test",
            input_text="test",
            response_model=DummyOutputSchema,
        )

    # Fallback model must NEVER have been called
    calls = mock_client.models.generate_content.call_args_list
    assert len(calls) == 1
    assert calls[0].kwargs["model"] == "gemini-3.6-flash"


# -----------------------------------------------------------------------------
# 4. Semantic Validation and Fallback Review Guard
# -----------------------------------------------------------------------------
def test_validate_extracted_group_detects_flaws():
    """Verify semantic validator catches period issues, invalid units, and bad page references."""
    # 1. Valid financials
    valid_fin = FinancialsSummary(
        years=[
            FiscalYearFinancials(
                period="FY2024",
                revenue_from_operations=Sourced(
                    value=1420.5, unit="INR Crore", page=12, status="found"
                ),
            )
        ]
    )
    errors = validate_extracted_group(valid_fin, "financials")
    assert errors == []

    # 2. Invalid financials: missing period, invalid status with null value, bad page number
    invalid_fin = FinancialsSummary(
        years=[
            FiscalYearFinancials(
                period="",  # missing required period
                revenue_from_operations=Sourced(
                    value=None, status="found"
                ),  # null value cannot be found
                ebitda=Sourced(
                    value=100.0, page=-5, status="found"
                ),  # page must be >= 1
                total_income=Sourced(
                    value="corrupted_text", unit="unrecognized_unit_xyz", status="found"
                ),
            )
        ]
    )
    errors = validate_extracted_group(invalid_fin, "financials")
    assert len(errors) >= 3
    assert any("required" in e for e in errors)
    assert any("null/missing" in e for e in errors)
    assert any("page reference" in e for e in errors)
    assert any("unrecognized unit" in e for e in errors)


def test_fallback_validation_failure_marked_for_review_not_fabricated(tmp_path):
    """If fallback model produces output that fails semantic validation, mark for review and reject values."""
    corrupted_financials = FinancialsSummary(
        years=[
            FiscalYearFinancials(
                period="Unknown Period",
                revenue_from_operations=Sourced(value=None, status="found"),
            )
        ]
    )

    mock_provider = MockLLMProvider(
        canned_responses={FinancialsSummary: corrupted_financials},
        model_name="gemini-3.6-flash",
        fallback_model_name="gemini-3.5-flash",
        simulate_primary_fallback=True,
        fallback_reason="Primary 3.6 timed out",
    )

    pipeline = ExtractionPipeline(
        provider=mock_provider,
        output_dir=tmp_path / "extracted",
    )

    parsed_doc = ParsedDocument(
        document_id="doc_test_fallback_review",
        file_name="test.pdf",
        page_count=5,
        char_count=500,
        file_size_bytes=1024,
        pages=[
            PageText(
                page_number=1, text="Test", char_count=4, has_extractable_text=True
            )
        ],
        chunks=[
            Chunk(
                chunk_id="c1",
                document_id="doc_test_fallback_review",
                section_name="financial_information",
                chunk_index=0,
                page_start=1,
                page_end=1,
                text="Financial Information",
                char_count=21,
            )
        ],
    )

    output = pipeline.extract(parsed_doc, force=True)

    # Financials must be marked review_required and review_required flag set to True
    assert output.group_status["financials"] == "review_required"
    assert output.review_required.get("financials") is True
    assert output.group_models["financials"] == "gemini-3.5-flash"
    # Fabricated values were rejected: empty model instantiated
    assert len(output.financials.years) == 0


# -----------------------------------------------------------------------------
# 5. Data Preservation and Resumption
# -----------------------------------------------------------------------------
def test_interrupted_analysis_resumes_without_duplicate_requests(tmp_path):
    """Verify that prior successfully extracted chunks are not re-requested or overwritten."""
    mock_provider = MockLLMProvider(
        model_name="gemini-3.6-flash",
        fallback_model_name="gemini-3.5-flash",
    )

    pipeline = ExtractionPipeline(
        provider=mock_provider,
        output_dir=tmp_path / "extracted",
    )

    doc_id = "doc_resume_test_123"
    doc_dir = tmp_path / "extracted" / doc_id
    doc_dir.mkdir(parents=True, exist_ok=True)

    # Pre-populate extraction with company_basics already successfully completed
    prior_output = ExtractionOutput(
        document_id=doc_id,
        company_basics=CompanyBasics(
            name=Sourced(
                value="Apex Logistics Infrastructure Limited", status="found", page=1
            )
        ),
        group_status={"company_basics": "success", "financials": "failed: timeout"},
        group_models={"company_basics": "gemini-3.6-flash"},
    )
    (doc_dir / "extraction.json").write_text(
        prior_output.model_dump_json(), encoding="utf-8"
    )

    parsed_doc = ParsedDocument(
        document_id=doc_id,
        file_name="test.pdf",
        page_count=3,
        char_count=300,
        file_size_bytes=1024,
        pages=[
            PageText(
                page_number=1,
                text="Apex Logistics",
                char_count=14,
                has_extractable_text=True,
            )
        ],
        chunks=[
            Chunk(
                chunk_id="c1",
                document_id=doc_id,
                section_name="summary_of_issue",
                chunk_index=0,
                page_start=1,
                page_end=1,
                text="Summary",
                char_count=7,
            )
        ],
    )

    initial_call_count = mock_provider.call_count
    new_output = pipeline.extract(parsed_doc, force=False)

    # company_basics was preserved and NOT re-requested
    assert (
        new_output.company_basics.name.value == "Apex Logistics Infrastructure Limited"
    )
    assert new_output.group_models["company_basics"] == "gemini-3.6-flash"
    # Provider was called for the remaining 8 groups, but NOT company_basics (total 8 calls, not 9)
    assert mock_provider.call_count == initial_call_count + 8
