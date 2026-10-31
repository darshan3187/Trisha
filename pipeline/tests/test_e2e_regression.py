"""End-to-end regression test exercising full extraction -> validation -> metrics calculation flow."""

from decimal import Decimal
from pathlib import Path

from ipo_pipeline.extraction.schema import (
    CompanyBasics,
    ExtractionOutput,
    FinancialsSummary,
    FiscalYearFinancials,
    IssueDetails,
    ObjectOfIssueItem,
    ObjectsOfIssue,
    PeerComparisonItem,
    PeersSummary,
    PromotersAndShareholders,
    Sourced,
)
from ipo_pipeline.metrics.calculator import MetricsCalculator
from ipo_pipeline.validation.config import ValidationConfig
from ipo_pipeline.validation.validator import ValidationPipeline


def test_full_pipeline_flow(tmp_path: Path) -> None:
    """Exercise complete flow:
    1. Construct structured extraction document.
    2. Run deterministic validation checks.
    3. Run metrics calculations.
    4. Save artifacts and verify output structure and mathematical validity.
    """
    doc = ExtractionOutput(
        document_id="synth_reg_001",
        company_basics=CompanyBasics(
            name=Sourced(value="Apex Infotech Limited", status="found", page=1),
            business_summary=Sourced(
                value="Cloud computing solutions", status="found", page=10
            ),
            sector=Sourced(value="Information Technology", status="found", page=12),
        ),
        issue_details=IssueDetails(
            issue_type=Sourced(value="Book Built", status="found", page=1),
            total_issue_size=Sourced(
                value=1000.0, unit="INR Crore", status="found", page=1
            ),
            fresh_issue_amount=Sourced(
                value=600.0, unit="INR Crore", status="found", page=1
            ),
            offer_for_sale_amount=Sourced(
                value=400.0, unit="INR Crore", status="found", page=1
            ),
            face_value=Sourced(value=10.0, unit="INR", status="found", page=1),
            price_band=Sourced(
                value="₹190 to ₹200", unit="INR", status="found", page=1
            ),
        ),
        promoters_and_shareholders=PromotersAndShareholders(
            promoter_names=Sourced(value="Founders Group", status="found", page=55),
            promoter_holding_pre_issue=Sourced(
                value=70.0, unit="%", status="found", page=56
            ),
            promoter_holding_post_issue=Sourced(
                value=55.0, unit="%", status="found", page=56
            ),
        ),
        financials=FinancialsSummary(
            years=[
                FiscalYearFinancials(
                    period="FY2024",
                    revenue_from_operations=Sourced(
                        value=2400.0, unit="INR Crore", status="found", page=70
                    ),
                    profit_after_tax=Sourced(
                        value=300.0, unit="INR Crore", status="found", page=70
                    ),
                    total_borrowings=Sourced(
                        value=400.0, unit="INR Crore", status="found", page=72
                    ),
                    net_worth=Sourced(
                        value=1200.0, unit="INR Crore", status="found", page=72
                    ),
                    total_assets=Sourced(
                        value=2000.0, unit="INR Crore", status="found", page=72
                    ),
                    diluted_eps=Sourced(
                        value=10.0, unit="INR", status="found", page=70
                    ),
                    nav_per_share=Sourced(
                        value=40.0, unit="INR", status="found", page=70
                    ),
                    cash_flow_from_operations=Sourced(
                        value=350.0, unit="INR Crore", status="found", page=73
                    ),
                ),
                FiscalYearFinancials(
                    period="FY2023",
                    revenue_from_operations=Sourced(
                        value=2000.0, unit="INR Crore", status="found", page=70
                    ),
                    profit_after_tax=Sourced(
                        value=240.0, unit="INR Crore", status="found", page=70
                    ),
                    net_worth=Sourced(
                        value=1000.0, unit="INR Crore", status="found", page=72
                    ),
                    cash_flow_from_operations=Sourced(
                        value=280.0, unit="INR Crore", status="found", page=73
                    ),
                ),
                FiscalYearFinancials(
                    period="FY2022",
                    revenue_from_operations=Sourced(
                        value=1500.0, unit="INR Crore", status="found", page=70
                    ),
                    profit_after_tax=Sourced(
                        value=180.0, unit="INR Crore", status="found", page=70
                    ),
                    net_worth=Sourced(
                        value=850.0, unit="INR Crore", status="found", page=72
                    ),
                ),
            ]
        ),
        objects_of_issue=ObjectsOfIssue(
            general_corporate_purposes_amount=Sourced(
                value=150.0, unit="INR Crore", status="found", page=45
            ),
            items=[
                ObjectOfIssueItem(
                    description=Sourced(value="Data Center Expansion", status="found"),
                    amount=Sourced(
                        value=450.0, unit="INR Crore", status="found", page=46
                    ),
                )
            ],
        ),
        peers=PeersSummary(
            peer_list=[
                PeerComparisonItem(
                    peer_name=Sourced(value="Peer One Ltd", status="found"),
                    pe_ratio=Sourced(value=22.5, status="found"),
                    pb_ratio=Sourced(value=4.5, status="found"),
                    roe_percent=Sourced(value=20.0, status="found"),
                ),
                PeerComparisonItem(
                    peer_name=Sourced(value="Peer Two Ltd", status="found"),
                    pe_ratio=Sourced(value=27.5, status="found"),
                    pb_ratio=Sourced(value=5.5, status="found"),
                    roe_percent=Sourced(value=18.5, status="found"),
                ),
            ]
        ),
    )

    # 1. Validation
    validator = ValidationPipeline(ValidationConfig())
    val_out = validator.validate(doc)
    assert val_out.is_valid is True
    assert val_out.confidence_summary.error_count == 0

    val_path = validator.save(val_out, tmp_path)
    assert val_path.exists()

    # 2. Metrics calculation
    calc = MetricsCalculator()
    met_out = calc.calculate_all(doc)

    # Price is upper cap 200.00
    # P/E = 200 / 10 = 20.00x
    assert met_out.valuation.pe_ratio_diluted.value == Decimal("20.00")
    # P/B = 200 / 40 = 5.00x
    assert met_out.valuation.pb_ratio_stated_nav.value == Decimal("5.00")

    # Debt-to-Equity = 400 / 1200 = 0.33x
    assert met_out.financial_health.debt_to_equity.value == Decimal("0.33")

    # Average ROE: PAT 300 / ((1200 + 1000) / 2) = 300 / 1100 = 27.27%
    assert met_out.financial_health.return_on_equity_average.value == Decimal("27.27")

    # Net Profit Margin: 300 / 2400 = 12.50%
    assert met_out.financial_health.net_profit_margin.value == Decimal("12.50")

    # Revenue YoY: (2400 - 2000) / 2000 = 20.00%
    assert met_out.financial_health.revenue_growth_yoy.value == Decimal("20.00")

    # 3-Year CAGR (2 periods): sqrt(2400 / 1500) - 1 = sqrt(1.60) - 1 = 1.2649 - 1 = 26.49%
    assert met_out.financial_health.revenue_cagr_3yr.value == Decimal("26.49")

    # Issue structure: Fresh share = 600 / 1000 = 60.00%
    assert met_out.issue_structure.fresh_issue_share_percent.value == Decimal("60.00")
    # OFS share = 400 / 1000 = 40.00%
    assert met_out.issue_structure.ofs_share_percent.value == Decimal("40.00")
    # GCP share = 150 / 600 = 25.00%
    assert met_out.issue_structure.gcp_share_percent.value == Decimal("25.00")

    # Peer median P/E = (22.5 + 27.5) / 2 = 25.00
    assert met_out.peer_comparison.pe_summary.median == Decimal("25.00")

    met_path = calc.save(met_out, tmp_path)
    assert met_path.exists()
