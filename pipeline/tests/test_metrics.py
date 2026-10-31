"""Hand-verified tests for IPO ratio formulas and edge-case behaviors."""

from decimal import Decimal

from ipo_pipeline.extraction.schema import (
    ExtractionOutput,
    FiscalYearFinancials,
    Sourced,
)
from ipo_pipeline.metrics.calculator import MetricsCalculator
from ipo_pipeline.metrics.formulas import (
    calculate_cagr,
    calculate_debt_to_equity,
    calculate_implied_market_cap,
    calculate_net_profit_margin,
    calculate_pb_ratio,
    calculate_pe_ratio,
    calculate_portion_share,
    calculate_return_on_equity,
    calculate_yoy_growth,
    compute_peer_summary,
)


def test_hand_calculated_pe_ratio() -> None:
    """Hand-calculated P/E:
    Issue price: Rs. 150.00
    Diluted EPS: Rs. 10.00
    Calculation: 150.00 / 10.00 = 15.00x
    """
    res = calculate_pe_ratio(
        issue_price=Decimal("150.00"),
        eps=Decimal("10.00"),
        is_diluted=True,
    )
    assert res.value == Decimal("15.00")
    assert res.unit == "x"
    assert res.metric_id == "M-PE-DILUTED"


def test_pe_ratio_missing_price_or_negative_eps() -> None:
    """Missing price or negative EPS must yield value=None with explanatory note, never zero."""
    # 1. Price is None (e.g. DRHP)
    res_no_price = calculate_pe_ratio(issue_price=None, eps=Decimal("12.50"))
    assert res_no_price.value is None
    assert "Price not available" in str(res_no_price.note)

    # 2. EPS is negative: -5.00 -> undefined
    res_neg_eps = calculate_pe_ratio(
        issue_price=Decimal("100.00"), eps=Decimal("-5.00")
    )
    assert res_neg_eps.value is None
    assert "non-positive" in str(res_neg_eps.note)

    # 3. EPS is zero: 0.00 -> undefined
    res_zero_eps = calculate_pe_ratio(
        issue_price=Decimal("100.00"), eps=Decimal("0.00")
    )
    assert res_zero_eps.value is None
    assert "non-positive" in str(res_zero_eps.note)


def test_hand_calculated_pb_ratio() -> None:
    """Hand-calculated P/B:
    Issue price: Rs. 210.00
    NAV per share: Rs. 70.00
    Calculation: 210.00 / 70.00 = 3.00x
    """
    res = calculate_pb_ratio(
        issue_price=Decimal("210.00"),
        nav_per_share=Decimal("70.00"),
    )
    assert res.value == Decimal("3.00")
    assert res.unit == "x"


def test_pb_ratio_negative_nav() -> None:
    """Negative NAV produces None with note."""
    res = calculate_pb_ratio(
        issue_price=Decimal("200.00"),
        nav_per_share=Decimal("-15.00"),
    )
    assert res.value is None
    assert "non-positive" in str(res.note)


def test_hand_calculated_implied_market_cap() -> None:
    """Hand-calculated Implied Market Cap:
    Issue Price: Rs. 100.00
    Total Post-Issue Shares: 50,000,000 shares
    Calculation: 100.00 * 50,000,000 = 5,000,000,000.00 INR (500 Crore)
    """
    res = calculate_implied_market_cap(
        issue_price=Decimal("100.00"),
        total_post_issue_shares=Decimal("50000000"),
    )
    assert res.value == Decimal("5000000000.00")
    assert res.unit == "INR"


def test_hand_calculated_debt_to_equity() -> None:
    """Hand-calculated Debt-to-Equity:
    Total Borrowings: 450.00 Cr
    Net Worth: 900.00 Cr
    Calculation: 450.00 / 900.00 = 0.50x
    """
    res = calculate_debt_to_equity(
        total_borrowings=Decimal("4500000000"),  # 450 Cr
        net_worth=Decimal("9000000000"),  # 900 Cr
    )
    assert res.value == Decimal("0.50")
    assert res.unit == "x"


def test_debt_to_equity_negative_net_worth() -> None:
    """Negative net worth produces None with warning note, not a misleading negative ratio."""
    res = calculate_debt_to_equity(
        total_borrowings=Decimal("500000000"),
        net_worth=Decimal("-200000000"),
    )
    assert res.value is None
    assert "non-positive" in str(res.note)


def test_hand_calculated_return_on_equity() -> None:
    """Hand-calculated Return on Equity:
    PAT: Rs. 180 Cr
    Closing Net Worth: Rs. 1,000 Cr
    Previous Year Net Worth: Rs. 800 Cr
    Average Net Worth: (1000 + 800) / 2 = 900 Cr
    Average ROE: (180 / 900) * 100 = 20.00%
    Closing ROE: (180 / 1000) * 100 = 18.00%
    """
    avg_res, closing_res = calculate_return_on_equity(
        pat=Decimal("1800000000"),
        net_worth_closing=Decimal("10000000000"),
        net_worth_previous=Decimal("8000000000"),
    )
    assert avg_res.value == Decimal("20.00")
    assert avg_res.unit == "%"
    assert closing_res.value == Decimal("18.00")
    assert closing_res.unit == "%"


def test_roe_with_negative_net_worth() -> None:
    """Negative net worth results in None for ROE."""
    avg_res, closing_res = calculate_return_on_equity(
        pat=Decimal("50000000"),
        net_worth_closing=Decimal("-100000000"),
    )
    assert closing_res.value is None
    assert "non-positive" in str(closing_res.note)


def test_hand_calculated_net_profit_margin() -> None:
    """Hand-calculated Net Profit Margin:
    PAT: Rs. 250 Cr
    Revenue from Operations: Rs. 2,000 Cr
    Calculation: (250 / 2000) * 100 = 12.50%
    """
    res = calculate_net_profit_margin(
        pat=Decimal("2500000000"),
        revenue=Decimal("20000000000"),
    )
    assert res.value == Decimal("12.50")
    assert res.unit == "%"


def test_hand_calculated_yoy_growth() -> None:
    """Hand-calculated YoY Growth:
    Current Year Revenue: Rs. 1,250 Cr
    Previous Year Revenue: Rs. 1,000 Cr
    Calculation: ((1250 - 1000) / 1000) * 100 = 25.00%
    """
    res = calculate_yoy_growth(
        current_val=Decimal("12500000000"),
        previous_val=Decimal("10000000000"),
        metric_name="Revenue",
    )
    assert res.value == Decimal("25.00")
    assert res.unit == "%"


def test_yoy_growth_negative_baseline() -> None:
    """If previous year PAT is negative or zero, percentage growth is undefined."""
    res = calculate_yoy_growth(
        current_val=Decimal("10000000"),
        previous_val=Decimal("-5000000"),
        metric_name="PAT",
    )
    assert res.value is None
    assert "non-positive" in str(res.note)


def test_hand_calculated_cagr_3yr() -> None:
    """Hand-calculated 3-Year CAGR (2 annual periods):
    Year 1 (Start): Rs. 100.00 Cr
    Year 3 (End): Rs. 144.00 Cr
    Compounding periods: 2
    Calculation: (144 / 100) ^ (1/2) - 1 = sqrt(1.44) - 1 = 1.20 - 1 = 20.00%
    """
    res = calculate_cagr(
        start_val=Decimal("1000000000"),
        end_val=Decimal("1440000000"),
        num_years=2,
        metric_name="Revenue",
    )
    assert res.value == Decimal("20.00")
    assert res.unit == "%"


def test_cagr_with_fewer_than_three_years() -> None:
    """CAGR with missing historical start value yields None."""
    res = calculate_cagr(
        start_val=None,
        end_val=Decimal("150000000"),
        num_years=2,
    )
    assert res.value is None
    assert "historical span" in str(res.note)


def test_cagr_with_negative_values() -> None:
    """CAGR with negative start or end values returns None."""
    res = calculate_cagr(
        start_val=Decimal("-100000"),
        end_val=Decimal("200000"),
        num_years=2,
    )
    assert res.value is None
    assert "strictly positive" in str(res.note)


def test_hand_calculated_issue_structure_shares() -> None:
    """Hand-calculated Offering Shares:
    Fresh Issue: Rs. 600 Cr
    Total Issue Size: Rs. 1,000 Cr
    Calculation: (600 / 1000) * 100 = 60.00%
    """
    res = calculate_portion_share(
        portion_val=Decimal("6000000000"),
        total_val=Decimal("10000000000"),
        name="Fresh Issue Share",
        metric_id="M-SHARE-FRESH",
    )
    assert res.value == Decimal("60.00")
    assert res.unit == "%"


def test_hand_calculated_peer_summary_statistics() -> None:
    """Hand-calculated Peer Statistics:
    Values: [12.0, 18.0, 24.0, 30.0, None]
    Valid peers: 4
    Median: (18.0 + 24.0) / 2 = 21.00
    Min: 12.00, Max: 30.00
    Missing: 1
    """
    stat = compute_peer_summary(
        values=[
            Decimal("12.0"),
            Decimal("18.0"),
            Decimal("24.0"),
            Decimal("30.0"),
            None,
        ],
        ratio_name="Peer P/E",
    )
    assert stat.valid_peers_count == 4
    assert stat.missing_peers_count == 1
    assert stat.median == Decimal("21.00")
    assert stat.min_value == Decimal("12.0")
    assert stat.max_value == Decimal("30.0")


def test_drhp_calculator_produces_no_valuation() -> None:
    """A DRHP with price placeholder produces None for all valuation multiples."""
    doc = ExtractionOutput(document_id="doc_drhp_test")
    doc.issue_details.price_band = Sourced(value="₹[●]", status="found")
    doc.financials.years = [
        FiscalYearFinancials(
            period="FY2024",
            diluted_eps=Sourced(value=25.0, status="found"),
            nav_per_share=Sourced(value=100.0, status="found"),
        )
    ]

    calc = MetricsCalculator()
    out = calc.calculate_all(doc, user_supplied_price=None)

    assert out.valuation.pe_ratio_diluted.value is None
    assert out.valuation.pb_ratio_stated_nav.value is None
    assert out.valuation.implied_market_cap.value is None
    assert "Price not available" in str(out.valuation.pe_ratio_diluted.note)


def test_rhp_calculator_computes_valuation_with_price() -> None:
    """An RHP or document with determined price band computes valid multiples."""
    doc = ExtractionOutput(document_id="doc_rhp_test")
    doc.issue_details.price_band = Sourced(value="₹200 to ₹210", status="found")
    doc.financials.years = [
        FiscalYearFinancials(
            period="FY2024",
            diluted_eps=Sourced(value=14.0, status="found"),
            nav_per_share=Sourced(value=70.0, status="found"),
        )
    ]

    calc = MetricsCalculator()
    out = calc.calculate_all(doc)

    # Upper cap is 210.00
    # P/E = 210 / 14 = 15.00x
    assert out.valuation.pe_ratio_diluted.value == Decimal("15.00")
    # P/B = 210 / 70 = 3.00x
    assert out.valuation.pb_ratio_stated_nav.value == Decimal("3.00")
