"""Deterministic mathematical formulas for IPO valuation and financial ratios."""

import math
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from ipo_pipeline.metrics.models import (
    MetricInput,
    MetricResult,
    PeerSummaryStat,
)


def _round_dec(val: Decimal, places: int = 2) -> Decimal:
    """Standard financial rounding to N decimal places using ROUND_HALF_UP."""
    q = Decimal("10") ** -places
    return val.quantize(q, rounding=ROUND_HALF_UP)


def calculate_pe_ratio(
    issue_price: Decimal | None,
    eps: Decimal | None,
    is_diluted: bool = True,
    price_page: int | None = None,
    eps_page: int | None = None,
    eps_raw: Any = None,
    price_raw: Any = None,
) -> MetricResult:
    """Formula: P/E Ratio = Issue Price / Earnings Per Share (EPS).

    Required Inputs:
      - issue_price (Decimal, INR): IPO offer price or cap price from price band.
      - eps (Decimal, INR): Annualized or full fiscal year EPS (diluted preferred).

    Units:
      - 'x' (Price-to-Earnings multiple).

    Missing Data & Edge Cases:
      - If issue_price is None: returns None with reason 'price_not_available'.
      - If eps is None: returns None with reason 'eps_not_available'.
      - If eps <= 0: returns None with note 'Negative or zero EPS; P/E ratio is undefined'.
    """
    inputs = [
        MetricInput(
            field_name="issue_price",
            raw_value=price_raw or issue_price,
            normalized_value=issue_price,
            unit="INR",
            page=price_page,
        ),
        MetricInput(
            field_name="diluted_eps" if is_diluted else "basic_eps",
            raw_value=eps_raw or eps,
            normalized_value=eps,
            unit="INR",
            page=eps_page,
        ),
    ]

    metric_id = "M-PE-DILUTED" if is_diluted else "M-PE-BASIC"
    name = (
        "Price-to-Earnings (Diluted EPS)"
        if is_diluted
        else "Price-to-Earnings (Basic EPS)"
    )
    formula_id = "F-PE-01"

    if issue_price is None:
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="x",
            formula_id=formula_id,
            inputs_used=inputs,
            note="Price not available (DRHP or unstated price band).",
        )

    if eps is None:
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="x",
            formula_id=formula_id,
            inputs_used=inputs,
            note="EPS not available.",
        )

    if eps <= Decimal("0"):
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="x",
            formula_id=formula_id,
            inputs_used=inputs,
            note=f"EPS is non-positive ({eps}); P/E multiple is undefined.",
        )

    pe_val = _round_dec(issue_price / eps, 2)
    return MetricResult(
        metric_id=metric_id,
        name=name,
        value=pe_val,
        unit="x",
        formula_id=formula_id,
        inputs_used=inputs,
    )


def calculate_pb_ratio(
    issue_price: Decimal | None,
    nav_per_share: Decimal | None,
    is_computed: bool = False,
    price_page: int | None = None,
    nav_page: int | None = None,
    price_raw: Any = None,
    nav_raw: Any = None,
) -> MetricResult:
    """Formula: P/B Ratio = Issue Price / Net Asset Value (NAV) per Share.

    Required Inputs:
      - issue_price (Decimal, INR): IPO offer price or cap price.
      - nav_per_share (Decimal, INR): Stated or computed book value per share.

    Units:
      - 'x' (Price-to-Book multiple).

    Missing Data & Edge Cases:
      - If issue_price is None: returns None with reason 'price_not_available'.
      - If nav_per_share is None: returns None with reason 'nav_not_available'.
      - If nav_per_share <= 0: returns None with note 'Negative or zero book value; P/B is undefined'.
    """
    inputs = [
        MetricInput(
            field_name="issue_price",
            raw_value=price_raw or issue_price,
            normalized_value=issue_price,
            unit="INR",
            page=price_page,
        ),
        MetricInput(
            field_name="computed_nav" if is_computed else "stated_nav_per_share",
            raw_value=nav_raw or nav_per_share,
            normalized_value=nav_per_share,
            unit="INR",
            page=nav_page,
        ),
    ]

    metric_id = "M-PB-COMPUTED" if is_computed else "M-PB-STATED"
    name = (
        "Price-to-Book (Computed NAV)" if is_computed else "Price-to-Book (Stated NAV)"
    )
    formula_id = "F-PB-01"

    if issue_price is None:
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="x",
            formula_id=formula_id,
            inputs_used=inputs,
            note="Price not available (DRHP or unstated price band).",
        )

    if nav_per_share is None:
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="x",
            formula_id=formula_id,
            inputs_used=inputs,
            note="Book value (NAV) per share not available.",
        )

    if nav_per_share <= Decimal("0"):
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="x",
            formula_id=formula_id,
            inputs_used=inputs,
            note=f"Net asset value per share is non-positive ({nav_per_share}); P/B is undefined.",
        )

    pb_val = _round_dec(issue_price / nav_per_share, 2)
    return MetricResult(
        metric_id=metric_id,
        name=name,
        value=pb_val,
        unit="x",
        formula_id=formula_id,
        inputs_used=inputs,
    )


def calculate_implied_market_cap(
    issue_price: Decimal | None,
    total_post_issue_shares: Decimal | None,
    price_page: int | None = None,
    shares_page: int | None = None,
) -> MetricResult:
    """Formula: Implied Market Cap = Issue Price * Total Post-Issue Shares.

    Units:
      - 'INR'
    """
    inputs = [
        MetricInput(
            field_name="issue_price",
            raw_value=issue_price,
            normalized_value=issue_price,
            unit="INR",
            page=price_page,
        ),
        MetricInput(
            field_name="total_post_issue_shares",
            raw_value=total_post_issue_shares,
            normalized_value=total_post_issue_shares,
            unit="shares",
            page=shares_page,
        ),
    ]

    metric_id = "M-VAL-MCAP"
    name = "Implied Market Capitalization at Issue Price"
    formula_id = "F-MCAP-01"

    if issue_price is None or total_post_issue_shares is None:
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="INR",
            formula_id=formula_id,
            inputs_used=inputs,
            note="Requires both issue price and total post-issue shares.",
        )

    mcap = _round_dec(issue_price * total_post_issue_shares, 2)
    return MetricResult(
        metric_id=metric_id,
        name=name,
        value=mcap,
        unit="INR",
        formula_id=formula_id,
        inputs_used=inputs,
        note="Implied at issue price based on post-issue shares.",
    )


def calculate_debt_to_equity(
    total_borrowings: Decimal | None,
    net_worth: Decimal | None,
    borrowings_page: int | None = None,
    nw_page: int | None = None,
    borrowings_raw: Any = None,
    nw_raw: Any = None,
) -> MetricResult:
    """Formula: Debt-to-Equity Ratio = Total Borrowings / Net Worth.

    Required Inputs:
      - total_borrowings (Decimal, canonical INR)
      - net_worth (Decimal, canonical INR)

    Units:
      - 'x' (Ratio)

    Missing Data & Edge Cases:
      - If net_worth <= 0: returns None with note 'Net worth is negative or zero; ratio undefined'.
    """
    inputs = [
        MetricInput(
            field_name="total_borrowings",
            raw_value=borrowings_raw or total_borrowings,
            normalized_value=total_borrowings,
            unit="INR",
            page=borrowings_page,
        ),
        MetricInput(
            field_name="net_worth",
            raw_value=nw_raw or net_worth,
            normalized_value=net_worth,
            unit="INR",
            page=nw_page,
        ),
    ]

    metric_id = "M-DE-RATIO"
    name = "Debt-to-Equity Ratio"
    formula_id = "F-DE-01"

    if total_borrowings is None or net_worth is None:
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="x",
            formula_id=formula_id,
            inputs_used=inputs,
            note="Total borrowings or net worth not available.",
        )

    if net_worth <= Decimal("0"):
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="x",
            formula_id=formula_id,
            inputs_used=inputs,
            note=f"Net worth is non-positive ({net_worth:,.0f} INR); Debt-to-Equity ratio is undefined.",
        )

    ratio = _round_dec(total_borrowings / net_worth, 2)
    return MetricResult(
        metric_id=metric_id,
        name=name,
        value=ratio,
        unit="x",
        formula_id=formula_id,
        inputs_used=inputs,
        note="Computed from total stated borrowings and net worth.",
    )


def calculate_return_on_equity(
    pat: Decimal | None,
    net_worth_closing: Decimal | None,
    net_worth_previous: Decimal | None = None,
    pat_page: int | None = None,
    nw_closing_page: int | None = None,
    nw_prev_page: int | None = None,
) -> tuple[MetricResult, MetricResult]:
    """Formula:
      - Average ROE = (PAT / Average Net Worth) * 100%
      - Closing ROE = (PAT / Closing Net Worth) * 100%

    Units:
      - '%' (Percentage return)
    """
    inputs_avg = [
        MetricInput(
            field_name="profit_after_tax",
            raw_value=pat,
            normalized_value=pat,
            unit="INR",
            page=pat_page,
        ),
        MetricInput(
            field_name="net_worth_closing",
            raw_value=net_worth_closing,
            normalized_value=net_worth_closing,
            unit="INR",
            page=nw_closing_page,
        ),
    ]
    if net_worth_previous is not None:
        inputs_avg.append(
            MetricInput(
                field_name="net_worth_previous",
                raw_value=net_worth_previous,
                normalized_value=net_worth_previous,
                unit="INR",
                page=nw_prev_page,
            )
        )

    # 1. Closing ROE
    if pat is None or net_worth_closing is None:
        closing_res = MetricResult(
            metric_id="M-ROE-CLOSING",
            name="Return on Equity (Closing Net Worth)",
            value=None,
            unit="%",
            formula_id="F-ROE-CLOSING",
            inputs_used=inputs_avg,
            note="PAT or closing net worth missing.",
        )
    elif net_worth_closing <= Decimal("0"):
        closing_res = MetricResult(
            metric_id="M-ROE-CLOSING",
            name="Return on Equity (Closing Net Worth)",
            value=None,
            unit="%",
            formula_id="F-ROE-CLOSING",
            inputs_used=inputs_avg,
            note="Closing net worth is non-positive; ROE is undefined.",
        )
    else:
        c_val = _round_dec((pat / net_worth_closing) * Decimal("100"), 2)
        closing_res = MetricResult(
            metric_id="M-ROE-CLOSING",
            name="Return on Equity (Closing Net Worth)",
            value=c_val,
            unit="%",
            formula_id="F-ROE-CLOSING",
            inputs_used=inputs_avg,
        )

    # 2. Average ROE
    if (
        pat is not None
        and net_worth_closing is not None
        and net_worth_previous is not None
    ):
        avg_nw = (net_worth_closing + net_worth_previous) / Decimal("2")
        if avg_nw <= Decimal("0"):
            avg_res = MetricResult(
                metric_id="M-ROE-AVG",
                name="Return on Equity (Average Net Worth)",
                value=None,
                unit="%",
                formula_id="F-ROE-AVG",
                inputs_used=inputs_avg,
                note="Average net worth is non-positive; ROE is undefined.",
            )
        else:
            a_val = _round_dec((pat / avg_nw) * Decimal("100"), 2)
            avg_res = MetricResult(
                metric_id="M-ROE-AVG",
                name="Return on Equity (Average Net Worth)",
                value=a_val,
                unit="%",
                formula_id="F-ROE-AVG",
                inputs_used=inputs_avg,
            )
    else:
        avg_res = MetricResult(
            metric_id="M-ROE-AVG",
            name="Return on Equity (Average Net Worth)",
            value=None,
            unit="%",
            formula_id="F-ROE-AVG",
            inputs_used=inputs_avg,
            note="Previous year net worth not available to compute 2-year average.",
        )

    return avg_res, closing_res


def calculate_net_profit_margin(
    pat: Decimal | None,
    revenue: Decimal | None,
    pat_page: int | None = None,
    rev_page: int | None = None,
) -> MetricResult:
    """Formula: Net Profit Margin = (PAT / Revenue from Operations) * 100%.

    Units:
      - '%'
    """
    inputs = [
        MetricInput(
            field_name="profit_after_tax",
            raw_value=pat,
            normalized_value=pat,
            unit="INR",
            page=pat_page,
        ),
        MetricInput(
            field_name="revenue_from_operations",
            raw_value=revenue,
            normalized_value=revenue,
            unit="INR",
            page=rev_page,
        ),
    ]

    metric_id = "M-NPM"
    name = "Net Profit Margin"
    formula_id = "F-NPM-01"

    if pat is None or revenue is None:
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="%",
            formula_id=formula_id,
            inputs_used=inputs,
            note="PAT or revenue missing.",
        )

    if revenue <= Decimal("0"):
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="%",
            formula_id=formula_id,
            inputs_used=inputs,
            note="Revenue from operations is non-positive; profit margin is undefined.",
        )

    npm = _round_dec((pat / revenue) * Decimal("100"), 2)
    return MetricResult(
        metric_id=metric_id,
        name=name,
        value=npm,
        unit="%",
        formula_id=formula_id,
        inputs_used=inputs,
    )


def calculate_yoy_growth(
    current_val: Decimal | None,
    previous_val: Decimal | None,
    metric_name: str = "Metric",
    metric_id: str = "M-GROWTH-YOY",
    curr_page: int | None = None,
    prev_page: int | None = None,
) -> MetricResult:
    """Formula: YoY Growth = ((Current Year - Previous Year) / Previous Year) * 100%.

    Units:
      - '%'

    Missing Data & Edge Cases:
      - If previous_val <= 0: returns None with note 'Baseline value is non-positive; percentage growth undefined'.
    """
    inputs = [
        MetricInput(
            field_name=f"{metric_name}_current",
            raw_value=current_val,
            normalized_value=current_val,
            unit="INR",
            page=curr_page,
        ),
        MetricInput(
            field_name=f"{metric_name}_previous",
            raw_value=previous_val,
            normalized_value=previous_val,
            unit="INR",
            page=prev_page,
        ),
    ]

    formula_id = "F-YOY-01"

    if current_val is None or previous_val is None:
        return MetricResult(
            metric_id=metric_id,
            name=f"{metric_name} YoY Growth",
            value=None,
            unit="%",
            formula_id=formula_id,
            inputs_used=inputs,
            note="Current or previous period value missing.",
        )

    if previous_val <= Decimal("0"):
        return MetricResult(
            metric_id=metric_id,
            name=f"{metric_name} YoY Growth",
            value=None,
            unit="%",
            formula_id=formula_id,
            inputs_used=inputs,
            note=f"Previous period {metric_name} is non-positive ({previous_val:,.0f}); percentage growth is undefined.",
        )

    growth = _round_dec(
        ((current_val - previous_val) / previous_val) * Decimal("100"), 2
    )
    return MetricResult(
        metric_id=metric_id,
        name=f"{metric_name} YoY Growth",
        value=growth,
        unit="%",
        formula_id=formula_id,
        inputs_used=inputs,
    )


def calculate_cagr(
    start_val: Decimal | None,
    end_val: Decimal | None,
    num_years: int = 2,
    metric_name: str = "Metric",
    metric_id: str = "M-CAGR-3YR",
    start_page: int | None = None,
    end_page: int | None = None,
) -> MetricResult:
    """Formula: CAGR = ((End Value / Start Value) ^ (1 / N) - 1) * 100%.

    Required Inputs:
      - start_val (Decimal): Oldest fiscal year figure.
      - end_val (Decimal): Latest fiscal year figure.
      - num_years (int): Number of compounding annual periods (typically 2 periods across 3 fiscal years).

    Units:
      - '%'

    Missing Data & Edge Cases:
      - If start_val <= 0 or end_val <= 0: returns None with note 'CAGR requires strictly positive starting and ending values'.
      - If num_years < 1: returns None.
    """
    inputs = [
        MetricInput(
            field_name=f"{metric_name}_start",
            raw_value=start_val,
            normalized_value=start_val,
            unit="INR",
            page=start_page,
        ),
        MetricInput(
            field_name=f"{metric_name}_end",
            raw_value=end_val,
            normalized_value=end_val,
            unit="INR",
            page=end_page,
        ),
    ]

    formula_id = "F-CAGR-01"

    if start_val is None or end_val is None:
        return MetricResult(
            metric_id=metric_id,
            name=f"{metric_name} CAGR ({num_years + 1} Periods / {num_years} Years)",
            value=None,
            unit="%",
            formula_id=formula_id,
            inputs_used=inputs,
            note=f"Requires full {num_years + 1}-year historical span.",
        )

    if start_val <= Decimal("0") or end_val <= Decimal("0"):
        return MetricResult(
            metric_id=metric_id,
            name=f"{metric_name} CAGR ({num_years + 1} Periods / {num_years} Years)",
            value=None,
            unit="%",
            formula_id=formula_id,
            inputs_used=inputs,
            note="CAGR requires strictly positive start and end values.",
        )

    if num_years < 1:
        return MetricResult(
            metric_id=metric_id,
            name=f"{metric_name} CAGR",
            value=None,
            unit="%",
            formula_id=formula_id,
            inputs_used=inputs,
            note="Number of periods must be at least 1.",
        )

    # Use float for fractional exponentiation, then convert back to Decimal
    try:
        ratio = float(end_val / start_val)
        cagr_float = (math.pow(ratio, 1.0 / num_years) - 1.0) * 100.0
        cagr_dec = _round_dec(Decimal(str(cagr_float)), 2)
        return MetricResult(
            metric_id=metric_id,
            name=f"{metric_name} CAGR ({num_years + 1} Periods / {num_years} Years)",
            value=cagr_dec,
            unit="%",
            formula_id=formula_id,
            inputs_used=inputs,
        )
    except (ValueError, OverflowError) as e:
        return MetricResult(
            metric_id=metric_id,
            name=f"{metric_name} CAGR",
            value=None,
            unit="%",
            formula_id=formula_id,
            inputs_used=inputs,
            note=f"Mathematical error during CAGR calculation: {e}",
        )


def calculate_portion_share(
    portion_val: Decimal | None,
    total_val: Decimal | None,
    name: str,
    metric_id: str,
    portion_page: int | None = None,
    total_page: int | None = None,
) -> MetricResult:
    """Formula: Share (%) = (Portion Amount / Total Amount) * 100%."""
    inputs = [
        MetricInput(
            field_name="portion_value",
            raw_value=portion_val,
            normalized_value=portion_val,
            page=portion_page,
        ),
        MetricInput(
            field_name="total_value",
            raw_value=total_val,
            normalized_value=total_val,
            page=total_page,
        ),
    ]

    formula_id = "F-SHARE-01"

    if portion_val is None or total_val is None:
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="%",
            formula_id=formula_id,
            inputs_used=inputs,
            note="Portion or total value missing.",
        )

    if total_val <= Decimal("0"):
        return MetricResult(
            metric_id=metric_id,
            name=name,
            value=None,
            unit="%",
            formula_id=formula_id,
            inputs_used=inputs,
            note="Total value is non-positive; share percentage is undefined.",
        )

    share = _round_dec((portion_val / total_val) * Decimal("100"), 2)
    return MetricResult(
        metric_id=metric_id,
        name=name,
        value=share,
        unit="%",
        formula_id=formula_id,
        inputs_used=inputs,
    )


def compute_peer_summary(
    values: list[Decimal | None],
    ratio_name: str,
) -> PeerSummaryStat:
    """Calculate median, minimum, and maximum across valid industry peer multiples."""
    valid = sorted([v for v in values if v is not None])
    missing_count = len(values) - len(valid)

    if not valid:
        return PeerSummaryStat(
            ratio_name=ratio_name,
            median=None,
            min_value=None,
            max_value=None,
            valid_peers_count=0,
            missing_peers_count=missing_count,
        )

    min_val = valid[0]
    max_val = valid[-1]

    n = len(valid)
    if n % 2 == 1:
        median_val = valid[n // 2]
    else:
        median_val = _round_dec((valid[(n // 2) - 1] + valid[n // 2]) / Decimal("2"), 2)

    return PeerSummaryStat(
        ratio_name=ratio_name,
        median=median_val,
        min_value=min_val,
        max_value=max_val,
        valid_peers_count=n,
        missing_peers_count=missing_count,
    )
