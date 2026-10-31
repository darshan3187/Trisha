"""Comprehensive tests for validation checks V-01 through V-10."""

import pytest

from ipo_pipeline.extraction.schema import (
    CompanyBasics,
    ExtractionOutput,
    FiscalYearFinancials,
    IssueDetails,
    ObjectOfIssueItem,
    ObjectsOfIssue,
    PromotersAndShareholders,
    Sourced,
)
from ipo_pipeline.validation.checks import (
    check_v01_required_fields,
    check_v02_balance_check,
    check_v03_consistent_units,
    check_v04_chronological_years,
    check_v05_issue_size_sum,
    check_v06_objects_of_issue_sum,
    check_v07_percentage_plausibility,
    check_v08_price_band_rhp,
    check_v09_citation_ambiguity_carried_forward,
    check_v10_yoy_jumps,
)
from ipo_pipeline.validation.config import ValidationConfig
from ipo_pipeline.validation.models import ValidationIssue


@pytest.fixture
def base_config() -> ValidationConfig:
    return ValidationConfig()


# --- V-01: Required Fields ---
def test_v01_passing() -> None:
    doc = ExtractionOutput(
        document_id="doc_v01_pass",
        company_basics=CompanyBasics(
            name=Sourced(value="Acme Corp Limited", status="found")
        ),
        issue_details=IssueDetails(
            total_issue_size=Sourced(value=500.0, status="found", unit="INR Crore"),
            face_value=Sourced(value=10.0, status="found"),
        ),
        promoters_and_shareholders=PromotersAndShareholders(
            promoter_names=Sourced(value="Jane Doe", status="found")
        ),
    )
    doc.financials.years = [
        FiscalYearFinancials(
            period="FY2024",
            revenue_from_operations=Sourced(
                value=100.0, status="found", unit="INR Crore"
            ),
            profit_after_tax=Sourced(value=15.0, status="found", unit="INR Crore"),
            net_worth=Sourced(value=50.0, status="found", unit="INR Crore"),
        )
    ]
    issues: list[ValidationIssue] = []
    check_v01_required_fields(doc, issues)
    assert len(issues) == 0


def test_v01_failing_missing_name_and_financials() -> None:
    doc = ExtractionOutput(
        document_id="doc_v01_fail",
        # Name is not_found
        company_basics=CompanyBasics(name=Sourced(value=None, status="not_found")),
    )
    issues: list[ValidationIssue] = []
    check_v01_required_fields(doc, issues)
    assert len(issues) == 1
    assert issues[0].id == "V-01"
    assert issues[0].severity == "error"
    assert "company_basics.name" in issues[0].affected_fields


def test_v01_missing_data_empty() -> None:
    doc = ExtractionOutput(document_id="doc_v01_empty")
    issues: list[ValidationIssue] = []
    check_v01_required_fields(doc, issues)
    assert len(issues) == 1
    assert issues[0].severity == "error"


# --- V-02: Balance Check ---
def test_v02_passing(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v02_pass")
    # Assets 1000 Cr, Net Worth 600 Cr, Borrowings 300 Cr (600 + 300 = 900 <= 1000)
    doc.financials.years = [
        FiscalYearFinancials(
            period="FY2024",
            total_assets=Sourced(
                value=1000.0, unit="INR Crore", page=50, status="found"
            ),
            net_worth=Sourced(value=600.0, unit="INR Crore", page=50, status="found"),
            total_borrowings=Sourced(
                value=300.0, unit="INR Crore", page=50, status="found"
            ),
        )
    ]
    issues: list[ValidationIssue] = []
    check_v02_balance_check(doc, base_config, issues)
    assert len(issues) == 0


def test_v02_failing_capital_exceeds_assets(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v02_fail")
    # Assets 1000 Cr, Net Worth 800 Cr, Borrowings 500 Cr (800 + 500 = 1300 Cr > 1000 Cr by 30%)
    doc.financials.years = [
        FiscalYearFinancials(
            period="FY2024",
            total_assets=Sourced(
                value=1000.0, unit="INR Crore", page=50, status="found"
            ),
            net_worth=Sourced(value=800.0, unit="INR Crore", page=50, status="found"),
            total_borrowings=Sourced(
                value=500.0, unit="INR Crore", page=50, status="found"
            ),
        )
    ]
    issues: list[ValidationIssue] = []
    check_v02_balance_check(doc, base_config, issues)
    assert len(issues) == 1
    assert issues[0].id == "V-02"
    assert issues[0].severity == "warning"
    assert 50 in issues[0].pages


def test_v02_missing_data(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v02_missing")
    doc.financials.years = [
        FiscalYearFinancials(
            period="FY2024",
            total_assets=Sourced(value=None, status="not_found"),
        )
    ]
    issues: list[ValidationIssue] = []
    check_v02_balance_check(doc, base_config, issues)
    assert len(issues) == 0


# --- V-03: Consistent Units ---
def test_v03_passing() -> None:
    doc = ExtractionOutput(document_id="doc_v03_pass")
    doc.financials.years = [
        FiscalYearFinancials(
            period="FY2024",
            revenue_from_operations=Sourced(
                value=500.0, unit="INR Crore", status="found"
            ),
            profit_after_tax=Sourced(value=50.0, unit="INR Crore", status="found"),
        )
    ]
    issues: list[ValidationIssue] = []
    check_v03_consistent_units(doc, issues)
    assert len(issues) == 0


def test_v03_failing_mixed_units() -> None:
    doc = ExtractionOutput(document_id="doc_v03_fail")
    # Revenue in Million, PAT in Lakh without explicit single denomination
    doc.financials.years = [
        FiscalYearFinancials(
            period="FY2024",
            revenue_from_operations=Sourced(
                value=500.0, unit="INR Million", status="found"
            ),
            profit_after_tax=Sourced(value=50.0, unit="INR Lakh", status="found"),
        )
    ]
    issues: list[ValidationIssue] = []
    check_v03_consistent_units(doc, issues)
    assert len(issues) == 1
    assert issues[0].id == "V-03"
    assert issues[0].severity == "warning"


def test_v03_missing_data() -> None:
    doc = ExtractionOutput(document_id="doc_v03_empty")
    issues: list[ValidationIssue] = []
    check_v03_consistent_units(doc, issues)
    assert len(issues) == 0


# --- V-04: Chronological Years ---
def test_v04_passing() -> None:
    doc = ExtractionOutput(document_id="doc_v04_pass")
    doc.financials.years = [
        FiscalYearFinancials(period="FY2024"),
        FiscalYearFinancials(period="FY2023"),
        FiscalYearFinancials(period="FY2022"),
    ]
    issues: list[ValidationIssue] = []
    check_v04_chronological_years(doc, issues)
    assert len(issues) == 0


def test_v04_failing_duplicate_years() -> None:
    doc = ExtractionOutput(document_id="doc_v04_fail_dup")
    doc.financials.years = [
        FiscalYearFinancials(period="FY2024"),
        FiscalYearFinancials(period="FY2024"),
    ]
    issues: list[ValidationIssue] = []
    check_v04_chronological_years(doc, issues)
    assert any(i.severity == "error" for i in issues)


def test_v04_failing_non_chronological() -> None:
    doc = ExtractionOutput(document_id="doc_v04_fail_order")
    doc.financials.years = [
        FiscalYearFinancials(period="FY2023"),
        FiscalYearFinancials(period="FY2024"),
        FiscalYearFinancials(period="FY2022"),
    ]
    issues: list[ValidationIssue] = []
    check_v04_chronological_years(doc, issues)
    assert any(i.severity == "warning" for i in issues)


def test_v04_missing_data() -> None:
    doc = ExtractionOutput(document_id="doc_v04_empty")
    issues: list[ValidationIssue] = []
    check_v04_chronological_years(doc, issues)
    assert len(issues) == 0


# --- V-05: Issue Size Reconciliation ---
def test_v05_passing(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v05_pass")
    # Fresh 300 Cr + OFS 200 Cr = 500 Cr
    doc.issue_details = IssueDetails(
        fresh_issue_amount=Sourced(value=300.0, unit="INR Crore", status="found"),
        offer_for_sale_amount=Sourced(value=200.0, unit="INR Crore", status="found"),
        total_issue_size=Sourced(value=500.0, unit="INR Crore", status="found"),
    )
    issues: list[ValidationIssue] = []
    check_v05_issue_size_sum(doc, base_config, issues)
    assert len(issues) == 0


def test_v05_failing_sum_mismatch(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v05_fail")
    # Fresh 300 Cr + OFS 200 Cr = 500 Cr != 600 Cr stated
    doc.issue_details = IssueDetails(
        fresh_issue_amount=Sourced(value=300.0, unit="INR Crore", status="found"),
        offer_for_sale_amount=Sourced(value=200.0, unit="INR Crore", status="found"),
        total_issue_size=Sourced(value=600.0, unit="INR Crore", status="found"),
    )
    issues: list[ValidationIssue] = []
    check_v05_issue_size_sum(doc, base_config, issues)
    assert len(issues) == 1
    assert issues[0].id == "V-05"


def test_v05_missing_data(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v05_missing")
    issues: list[ValidationIssue] = []
    check_v05_issue_size_sum(doc, base_config, issues)
    assert len(issues) == 0


# --- V-06: Objects of Issue Sum ---
def test_v06_passing(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v06_pass")
    doc.issue_details.fresh_issue_amount = Sourced(
        value=100.0, unit="INR Crore", status="found"
    )
    doc.objects_of_issue = ObjectsOfIssue(
        general_corporate_purposes_amount=Sourced(
            value=25.0, unit="INR Crore", status="found"
        ),
        items=[
            ObjectOfIssueItem(
                description=Sourced(value="Capex"),
                amount=Sourced(value=75.0, unit="INR Crore", status="found"),
            )
        ],
    )
    issues: list[ValidationIssue] = []
    check_v06_objects_of_issue_sum(doc, base_config, issues)
    assert len(issues) == 0


def test_v06_failing_sum_differs(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v06_diff")
    # Fresh 100 Cr, but items sum to 60 Cr
    doc.issue_details.fresh_issue_amount = Sourced(
        value=100.0, unit="INR Crore", status="found"
    )
    doc.objects_of_issue = ObjectsOfIssue(
        items=[
            ObjectOfIssueItem(
                description=Sourced(value="Debt repayment"),
                amount=Sourced(value=60.0, unit="INR Crore", status="found"),
            )
        ]
    )
    issues: list[ValidationIssue] = []
    check_v06_objects_of_issue_sum(doc, base_config, issues)
    assert len(issues) == 1
    assert issues[0].id == "V-06"
    assert issues[0].severity == "info"


def test_v06_missing_data(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v06_empty")
    issues: list[ValidationIssue] = []
    check_v06_objects_of_issue_sum(doc, base_config, issues)
    assert len(issues) == 0


# --- V-07: Percentage Plausibility ---
def test_v07_passing(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v07_pass")
    doc.promoters_and_shareholders = PromotersAndShareholders(
        promoter_holding_pre_issue=Sourced(value=75.0, status="found"),
        promoter_holding_post_issue=Sourced(value=60.0, status="found"),
    )
    issues: list[ValidationIssue] = []
    check_v07_percentage_plausibility(doc, base_config, issues)
    assert len(issues) == 0


def test_v07_failing_out_of_range(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v07_out_of_range")
    doc.promoters_and_shareholders = PromotersAndShareholders(
        promoter_holding_pre_issue=Sourced(value=120.0, status="found")
    )
    issues: list[ValidationIssue] = []
    check_v07_percentage_plausibility(doc, base_config, issues)
    assert any(i.severity == "error" for i in issues)


def test_v07_failing_post_greater_than_pre(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v07_reverse_dilution")
    doc.promoters_and_shareholders = PromotersAndShareholders(
        promoter_holding_pre_issue=Sourced(value=50.0, status="found"),
        promoter_holding_post_issue=Sourced(value=75.0, status="found"),
    )
    issues: list[ValidationIssue] = []
    check_v07_percentage_plausibility(doc, base_config, issues)
    assert any(i.severity == "warning" for i in issues)


def test_v07_missing_data(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v07_empty")
    issues: list[ValidationIssue] = []
    check_v07_percentage_plausibility(doc, base_config, issues)
    assert len(issues) == 0


# --- V-08: Price Band Logic ---
def test_v08_passing() -> None:
    doc = ExtractionOutput(document_id="doc_v08_pass")
    doc.issue_details.price_band = Sourced(value="₹100 to ₹105", status="found")
    issues: list[ValidationIssue] = []
    check_v08_price_band_rhp(doc, issues)
    assert len(issues) == 0


def test_v08_failing_low_greater_than_high() -> None:
    doc = ExtractionOutput(document_id="doc_v08_fail")
    doc.issue_details.price_band = Sourced(value="₹150 to ₹100", status="found")
    issues: list[ValidationIssue] = []
    check_v08_price_band_rhp(doc, issues)
    assert len(issues) == 1
    assert issues[0].severity == "error"


def test_v08_missing_or_placeholder_drhp() -> None:
    doc = ExtractionOutput(document_id="doc_v08_drhp")
    doc.issue_details.price_band = Sourced(value="₹[●]", status="found")
    issues: list[ValidationIssue] = []
    check_v08_price_band_rhp(doc, issues)
    assert len(issues) == 0


# --- V-09: Ambiguous Citations Carried Forward ---
def test_v09_passing_zero_ambiguous() -> None:
    doc = ExtractionOutput(document_id="doc_v09_pass")
    doc.company_basics.name = Sourced(value="Alpha Inc", status="found")
    issues: list[ValidationIssue] = []
    check_v09_citation_ambiguity_carried_forward(doc, issues)
    assert len(issues) == 0


def test_v09_failing_carries_warning() -> None:
    doc = ExtractionOutput(document_id="doc_v09_ambig")
    doc.company_basics.name = Sourced(
        value="Ambiguous Name", status="ambiguous", page=12
    )
    issues: list[ValidationIssue] = []
    check_v09_citation_ambiguity_carried_forward(doc, issues)
    assert len(issues) == 1
    assert issues[0].id == "V-09"
    assert issues[0].severity == "warning"
    assert 12 in issues[0].pages


# --- V-10: Large YoY Jumps ---
def test_v10_passing_normal_growth(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v10_pass")
    doc.financials.years = [
        FiscalYearFinancials(
            period="FY2024",
            revenue_from_operations=Sourced(
                value=120.0, unit="INR Crore", status="found"
            ),
        ),
        FiscalYearFinancials(
            period="FY2023",
            revenue_from_operations=Sourced(
                value=100.0, unit="INR Crore", status="found"
            ),
        ),
    ]
    issues: list[ValidationIssue] = []
    check_v10_yoy_jumps(doc, base_config, issues)
    assert len(issues) == 0


def test_v10_failing_jump_over_200_pct(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v10_jump")
    # Revenue jumps from 100 Cr to 500 Cr (400% growth > 200% threshold)
    doc.financials.years = [
        FiscalYearFinancials(
            period="FY2024",
            revenue_from_operations=Sourced(
                value=500.0, unit="INR Crore", status="found"
            ),
        ),
        FiscalYearFinancials(
            period="FY2023",
            revenue_from_operations=Sourced(
                value=100.0, unit="INR Crore", status="found"
            ),
        ),
    ]
    issues: list[ValidationIssue] = []
    check_v10_yoy_jumps(doc, base_config, issues)
    assert len(issues) == 1
    assert issues[0].id == "V-10"
    assert issues[0].severity == "info"


def test_v10_missing_data(base_config: ValidationConfig) -> None:
    doc = ExtractionOutput(document_id="doc_v10_empty")
    issues: list[ValidationIssue] = []
    check_v10_yoy_jumps(doc, base_config, issues)
    assert len(issues) == 0
