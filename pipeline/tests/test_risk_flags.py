"""Comprehensive tests for deterministic red-flag screening engine (R-01 through R-12)."""

from ipo_pipeline.extraction.schema import (
    CompanyBasics,
    ExtractionOutput,
    FinancialsSummary,
    FiscalYearFinancials,
    IssueDetails,
    ObjectsOfIssue,
    PromotersAndShareholders,
    Sourced,
)
from ipo_pipeline.metrics.calculator import MetricsCalculator
from ipo_pipeline.risk.flags import RedFlagEngine
from ipo_pipeline.validation.models import (
    ConfidenceSummary,
    ValidationIssue,
    ValidationOutput,
)


def _create_sample_extraction(
    ofs_amount: float = 200.0,
    fresh_amount: float = 800.0,
    gcp_amount: float = 100.0,
    cfo_values: list[float] | None = None,
    pat_values: list[float] | None = None,
    borrowings: float = 400.0,
    net_worth: float = 1000.0,
) -> ExtractionOutput:
    if cfo_values is None:
        cfo_values = [150.0, 120.0, 100.0]
    if pat_values is None:
        pat_values = [200.0, 180.0, 150.0]

    years = []
    periods = ["FY2024", "FY2023", "FY2022"]
    for i, p in enumerate(periods):
        years.append(
            FiscalYearFinancials(
                period=p,
                revenue_from_operations=Sourced(
                    value=2000.0 + i * 100, unit="INR Crore", status="found", page=70
                ),
                profit_after_tax=Sourced(
                    value=pat_values[i], unit="INR Crore", status="found", page=70
                ),
                net_worth=Sourced(
                    value=net_worth, unit="INR Crore", status="found", page=72
                ),
                total_borrowings=Sourced(
                    value=borrowings, unit="INR Crore", status="found", page=72
                ),
                cash_flow_from_operations=Sourced(
                    value=cfo_values[i], unit="INR Crore", status="found", page=73
                ),
            )
        )

    return ExtractionOutput(
        document_id="doc_test_flags",
        company_basics=CompanyBasics(
            name=Sourced(value="Test Corp", status="found", page=1)
        ),
        issue_details=IssueDetails(
            total_issue_size=Sourced(
                value=ofs_amount + fresh_amount,
                unit="INR Crore",
                status="found",
                page=2,
            ),
            fresh_issue_amount=Sourced(
                value=fresh_amount, unit="INR Crore", status="found", page=2
            ),
            offer_for_sale_amount=Sourced(
                value=ofs_amount, unit="INR Crore", status="found", page=2
            ),
            face_value=Sourced(value=10.0, unit="INR", status="found", page=2),
        ),
        objects_of_issue=ObjectsOfIssue(
            general_corporate_purposes_amount=Sourced(
                value=gcp_amount, unit="INR Crore", status="found", page=15
            )
        ),
        promoters_and_shareholders=PromotersAndShareholders(
            promoter_holding_post_issue=Sourced(
                value=60.0, unit="%", status="found", page=30
            )
        ),
        financials=FinancialsSummary(years=years),
    )


def _empty_validation() -> ValidationOutput:
    return ValidationOutput(
        document_id="doc_test_flags",
        schema_version="1.0.0",
        confidence_summary=ConfidenceSummary(
            error_count=0, warning_count=0, info_count=0
        ),
        issues=[],
    )


# --- R-01: OFS Share Tests ---
def test_r01_ofs_share_raised_high_attention() -> None:
    # 85% OFS -> high_attention (threshold >= 80%)
    ext = _create_sample_extraction(ofs_amount=850.0, fresh_amount=150.0)
    metrics = MetricsCalculator().calculate(ext)
    engine = RedFlagEngine()
    out = engine.evaluate(ext, _empty_validation(), metrics)

    r01_flags = [f for f in out.flags if f.id == "R-01"]
    assert len(r01_flags) == 1
    assert r01_flags[0].severity == "high_attention"
    assert "85.0%" in r01_flags[0].explanation


def test_r01_ofs_share_raised_attention() -> None:
    # 60% OFS -> attention (threshold >= 50%)
    ext = _create_sample_extraction(ofs_amount=600.0, fresh_amount=400.0)
    metrics = MetricsCalculator().calculate(ext)
    out = RedFlagEngine().evaluate(ext, _empty_validation(), metrics)

    r01_flags = [f for f in out.flags if f.id == "R-01"]
    assert len(r01_flags) == 1
    assert r01_flags[0].severity == "attention"


def test_r01_ofs_share_not_raised_below_threshold() -> None:
    # 20% OFS -> clean
    ext = _create_sample_extraction(ofs_amount=200.0, fresh_amount=800.0)
    metrics = MetricsCalculator().calculate(ext)
    out = RedFlagEngine().evaluate(ext, _empty_validation(), metrics)

    r01_flags = [f for f in out.flags if f.id == "R-01"]
    assert len(r01_flags) == 0


# --- R-02: GCP Share Tests ---
def test_r02_gcp_share_raised_high_attention() -> None:
    # GCP = 250 Cr out of 1000 Cr Fresh -> 25% -> high_attention
    ext = _create_sample_extraction(fresh_amount=1000.0, gcp_amount=250.0)
    metrics = MetricsCalculator().calculate(ext)
    out = RedFlagEngine().evaluate(ext, _empty_validation(), metrics)

    r02_flags = [f for f in out.flags if f.id == "R-02"]
    assert len(r02_flags) == 1
    assert r02_flags[0].severity == "high_attention"


def test_r02_gcp_share_not_raised() -> None:
    # GCP = 100 Cr out of 1000 Cr Fresh -> 10% -> clean
    ext = _create_sample_extraction(fresh_amount=1000.0, gcp_amount=100.0)
    metrics = MetricsCalculator().calculate(ext)
    out = RedFlagEngine().evaluate(ext, _empty_validation(), metrics)

    r02_flags = [f for f in out.flags if f.id == "R-02"]
    assert len(r02_flags) == 0


# --- R-03: Cash Flow Tests ---
def test_r03_cash_flow_persistent_negative() -> None:
    # 2 negative CFO years -> high_attention
    ext = _create_sample_extraction(cfo_values=[-50.0, -20.0, 10.0])
    metrics = MetricsCalculator().calculate(ext)
    out = RedFlagEngine().evaluate(ext, _empty_validation(), metrics)

    r03_flags = [f for f in out.flags if f.id == "R-03"]
    assert len(r03_flags) == 1
    assert r03_flags[0].severity == "high_attention"


def test_r03_cash_flow_single_negative() -> None:
    # 1 negative CFO year -> attention
    ext = _create_sample_extraction(cfo_values=[-50.0, 100.0, 80.0])
    metrics = MetricsCalculator().calculate(ext)
    out = RedFlagEngine().evaluate(ext, _empty_validation(), metrics)

    r03_flags = [f for f in out.flags if f.id == "R-03"]
    assert len(r03_flags) == 1
    assert r03_flags[0].severity == "attention"


# --- R-04: PAT Health Tests ---
def test_r04_pat_health_loss_making() -> None:
    # Latest PAT negative -> high_attention
    ext = _create_sample_extraction(pat_values=[-100.0, 50.0, 20.0])
    metrics = MetricsCalculator().calculate(ext)
    out = RedFlagEngine().evaluate(ext, _empty_validation(), metrics)

    r04_flags = [f for f in out.flags if f.id == "R-04"]
    assert len(r04_flags) == 1
    assert r04_flags[0].severity == "high_attention"
    assert "loss" in r04_flags[0].explanation.lower()


def test_r04_pat_consecutive_declines() -> None:
    # 300 -> 250 -> 200 (consecutive drop)
    ext = _create_sample_extraction(pat_values=[200.0, 250.0, 300.0])
    metrics = MetricsCalculator().calculate(ext)
    out = RedFlagEngine().evaluate(ext, _empty_validation(), metrics)

    r04_flags = [f for f in out.flags if f.id == "R-04"]
    assert len(r04_flags) == 1
    assert r04_flags[0].severity == "attention"


# --- R-05: Debt to Equity Tests ---
def test_r05_debt_to_equity_high_attention() -> None:
    # Borrowings 3500 Cr, Net Worth 1000 Cr -> D/E = 3.5x >= 3.0x -> high_attention
    ext = _create_sample_extraction(borrowings=3500.0, net_worth=1000.0)
    metrics = MetricsCalculator().calculate(ext)
    out = RedFlagEngine().evaluate(ext, _empty_validation(), metrics)

    r05_flags = [f for f in out.flags if f.id == "R-05"]
    assert len(r05_flags) == 1
    assert r05_flags[0].severity == "high_attention"


def test_r05_debt_to_equity_clean() -> None:
    # Borrowings 200 Cr, Net Worth 1000 Cr -> D/E = 0.20x -> clean
    ext = _create_sample_extraction(borrowings=200.0, net_worth=1000.0)
    metrics = MetricsCalculator().calculate(ext)
    out = RedFlagEngine().evaluate(ext, _empty_validation(), metrics)

    r05_flags = [f for f in out.flags if f.id == "R-05"]
    assert len(r05_flags) == 0


# --- R-11: Validation Carryover Tests ---
def test_r11_validation_carryover() -> None:
    ext = _create_sample_extraction()
    metrics = MetricsCalculator().calculate(ext)
    val = ValidationOutput(
        document_id="doc_test_flags",
        schema_version="1.0.0",
        confidence_summary=ConfidenceSummary(
            error_count=0, warning_count=1, info_count=0
        ),
        issues=[
            ValidationIssue(
                id="V-02",
                severity="warning",
                message="Balance check mismatch of 3%",
                affected_fields=["total_assets"],
                pages=[72],
            )
        ],
    )
    out = RedFlagEngine().evaluate(ext, val, metrics)
    r11_flags = [f for f in out.flags if f.id == "R-11"]
    assert len(r11_flags) == 1
    assert r11_flags[0].severity == "attention"
    assert "V-02" in r11_flags[0].explanation


# --- R-12: Missing Information Could-Not-Check Tests ---
def test_r12_missing_information_emitted() -> None:
    # Missing issue details entirely
    ext = ExtractionOutput(document_id="doc_empty")
    metrics = MetricsCalculator().calculate(ext)
    out = RedFlagEngine().evaluate(ext, _empty_validation(), metrics)

    r12_flags = [f for f in out.flags if f.id == "R-12"]
    assert len(r12_flags) >= 1
    assert all(f.severity == "info" for f in r12_flags)
