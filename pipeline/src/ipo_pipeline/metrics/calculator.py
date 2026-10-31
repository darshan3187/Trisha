"""Orchestrator calculating comprehensive IPO valuation, health, structure, and peer metrics."""

import contextlib
import re
from decimal import Decimal
from pathlib import Path
from typing import Any

from ipo_pipeline.extraction.schema import ExtractionOutput, FiscalYearFinancials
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
from ipo_pipeline.metrics.models import (
    FinancialHealthMetrics,
    IssueStructureMetrics,
    MetricInput,
    MetricResult,
    MetricsOutput,
    ObjectCategoryShare,
    PeerComparisonMetrics,
    ValuationMetrics,
)
from ipo_pipeline.units import (
    normalize_to_canonical,
    parse_to_decimal,
)


class MetricsCalculator:
    """Calculates all standardized metrics deterministically from an ExtractionOutput."""

    def __init__(self) -> None:
        pass

    @staticmethod
    def extract_issue_price(
        extraction: ExtractionOutput, user_supplied_price: Decimal | None = None
    ) -> tuple[Decimal | None, int | None, Any]:
        """Determine issue price from user input or extracted price band (cap price)."""
        if user_supplied_price is not None:
            return user_supplied_price, None, str(user_supplied_price)

        pb_node = extraction.issue_details.price_band
        if pb_node.value is None or pb_node.status != "found":
            return None, None, None

        val_str = str(pb_node.value).strip()
        # If placeholder or undetermined (e.g. DRHP)
        if "[●]" in val_str or "to be determined" in val_str.lower():
            return None, pb_node.page, val_str

        # Look for numbers in price band (e.g., '100 - 105' -> cap 105)
        numbers = re.findall(r"\d+(?:\.\d+)?", val_str.replace(",", ""))
        if numbers:
            try:
                # Use upper cap price for conservative valuation multiples
                cap_price = Decimal(numbers[-1])
                return cap_price, pb_node.page, val_str
            except Exception:
                return None, pb_node.page, val_str

        return None, pb_node.page, val_str

    def calculate_valuation(
        self,
        extraction: ExtractionOutput,
        issue_price: Decimal | None,
        price_page: int | None,
        price_raw: Any,
        latest_year: FiscalYearFinancials | None,
    ) -> ValuationMetrics:
        """Calculate P/E, P/B, and implied market cap."""
        # EPS inputs
        diluted_eps: Decimal | None = None
        basic_eps: Decimal | None = None
        eps_diluted_page: int | None = None
        eps_basic_page: int | None = None

        if latest_year:
            if (
                latest_year.diluted_eps.value is not None
                and latest_year.diluted_eps.status == "found"
            ):
                try:
                    diluted_eps = parse_to_decimal(latest_year.diluted_eps.value)
                    eps_diluted_page = latest_year.diluted_eps.page
                except Exception:
                    pass

            if (
                latest_year.basic_eps.value is not None
                and latest_year.basic_eps.status == "found"
            ):
                try:
                    basic_eps = parse_to_decimal(latest_year.basic_eps.value)
                    eps_basic_page = latest_year.basic_eps.page
                except Exception:
                    pass

        pe_diluted = calculate_pe_ratio(
            issue_price=issue_price,
            eps=diluted_eps,
            is_diluted=True,
            price_page=price_page,
            eps_page=eps_diluted_page,
            price_raw=price_raw,
            eps_raw=latest_year.diluted_eps.value if latest_year else None,
        )

        pe_basic = calculate_pe_ratio(
            issue_price=issue_price,
            eps=basic_eps,
            is_diluted=False,
            price_page=price_page,
            eps_page=eps_basic_page,
            price_raw=price_raw,
            eps_raw=latest_year.basic_eps.value if latest_year else None,
        )

        # NAV per share
        stated_nav: Decimal | None = None
        stated_nav_page: int | None = None
        if latest_year and latest_year.nav_per_share.value is not None:
            try:
                stated_nav = parse_to_decimal(latest_year.nav_per_share.value)
                stated_nav_page = latest_year.nav_per_share.page
            except Exception:
                pass

        pb_stated = calculate_pb_ratio(
            issue_price=issue_price,
            nav_per_share=stated_nav,
            is_computed=False,
            price_page=price_page,
            nav_page=stated_nav_page,
            price_raw=price_raw,
            nav_raw=latest_year.nav_per_share.value if latest_year else None,
        )

        # Computed NAV from Net Worth / Total Shares if shares and net worth are present
        pb_computed = MetricResult(
            metric_id="M-PB-COMPUTED",
            name="Price-to-Book (Computed NAV)",
            value=None,
            unit="x",
            formula_id="F-PB-02",
            note="Computed NAV requires separate pre-issue share count and net worth.",
        )

        # Implied market cap
        # If total post-issue shares is present
        shares_val: Decimal | None = None
        shares_page: int | None = None
        tot_shares_node = extraction.issue_details.total_issue_size
        if (
            tot_shares_node.unit
            and "share" in tot_shares_node.unit.lower()
            and tot_shares_node.value is not None
        ):
            try:
                norm_shares = normalize_to_canonical(
                    tot_shares_node.value, tot_shares_node.unit
                )
                if norm_shares:
                    shares_val = norm_shares.canonical_value
                    shares_page = tot_shares_node.page
            except Exception:
                pass

        implied_mcap = calculate_implied_market_cap(
            issue_price=issue_price,
            total_post_issue_shares=shares_val,
            price_page=price_page,
            shares_page=shares_page,
        )

        return ValuationMetrics(
            pe_ratio_diluted=pe_diluted,
            pe_ratio_basic=pe_basic,
            pb_ratio_stated_nav=pb_stated,
            pb_ratio_computed_nav=pb_computed,
            implied_market_cap=implied_mcap,
        )

    def calculate_financial_health(
        self,
        years: list[FiscalYearFinancials],
    ) -> FinancialHealthMetrics:
        """Calculate leverage, profitability, historical growth, and cash flow stability."""
        if not years:
            empty_res = MetricResult(
                metric_id="M-EMPTY",
                name="Unavailable",
                value=None,
                formula_id="F-NONE",
                note="No fiscal reporting periods extracted.",
            )
            return FinancialHealthMetrics(
                debt_to_equity=empty_res,
                return_on_equity_average=empty_res,
                return_on_equity_closing=empty_res,
                stated_ronw=empty_res,
                net_profit_margin=empty_res,
                revenue_growth_yoy=empty_res,
                revenue_cagr_3yr=empty_res,
                pat_growth_yoy=empty_res,
                pat_cagr_3yr=empty_res,
            )

        latest_yr = years[0]
        prev_yr = years[1] if len(years) > 1 else None
        oldest_yr = years[-1] if len(years) >= 2 else None

        # 1. Debt to Equity
        debt_val: Decimal | None = None
        nw_val: Decimal | None = None
        if latest_yr.total_borrowings.value is not None:
            try:
                n = normalize_to_canonical(
                    latest_yr.total_borrowings.value, latest_yr.total_borrowings.unit
                )
                if n:
                    debt_val = n.canonical_value
            except Exception:
                pass

        if latest_yr.net_worth.value is not None:
            try:
                n = normalize_to_canonical(
                    latest_yr.net_worth.value, latest_yr.net_worth.unit
                )
                if n:
                    nw_val = n.canonical_value
            except Exception:
                pass

        debt_to_equity = calculate_debt_to_equity(
            total_borrowings=debt_val,
            net_worth=nw_val,
            borrowings_page=latest_yr.total_borrowings.page,
            nw_page=latest_yr.net_worth.page,
            borrowings_raw=latest_yr.total_borrowings.value,
            nw_raw=latest_yr.net_worth.value,
        )

        # 2. Return on Equity (Average and Closing)
        pat_val: Decimal | None = None
        if latest_yr.profit_after_tax.value is not None:
            try:
                n = normalize_to_canonical(
                    latest_yr.profit_after_tax.value, latest_yr.profit_after_tax.unit
                )
                if n:
                    pat_val = n.canonical_value
            except Exception:
                pass

        prev_nw_val: Decimal | None = None
        if prev_yr and prev_yr.net_worth.value is not None:
            try:
                n = normalize_to_canonical(
                    prev_yr.net_worth.value, prev_yr.net_worth.unit
                )
                if n:
                    prev_nw_val = n.canonical_value
            except Exception:
                pass

        roe_avg, roe_closing = calculate_return_on_equity(
            pat=pat_val,
            net_worth_closing=nw_val,
            net_worth_previous=prev_nw_val,
            pat_page=latest_yr.profit_after_tax.page,
            nw_closing_page=latest_yr.net_worth.page,
            nw_prev_page=prev_yr.net_worth.page if prev_yr else None,
        )

        # Stated RoNW
        stated_ronw_val: Decimal | None = None
        if latest_yr.ronw.value is not None:
            with contextlib.suppress(Exception):
                stated_ronw_val = parse_to_decimal(latest_yr.ronw.value)

        stated_ronw = MetricResult(
            metric_id="M-RONW-STATED",
            name="Stated Return on Net Worth (RoNW)",
            value=stated_ronw_val,
            unit="%",
            formula_id="F-RONW-STATED",
            inputs_used=[
                MetricInput(
                    field_name="ronw",
                    raw_value=latest_yr.ronw.value,
                    normalized_value=stated_ronw_val,
                    unit="%",
                    page=latest_yr.ronw.page,
                )
            ],
            note="Stated directly in offer document.",
        )

        # 3. Net Profit Margin
        rev_val: Decimal | None = None
        if latest_yr.revenue_from_operations.value is not None:
            try:
                n = normalize_to_canonical(
                    latest_yr.revenue_from_operations.value,
                    latest_yr.revenue_from_operations.unit,
                )
                if n:
                    rev_val = n.canonical_value
            except Exception:
                pass

        npm = calculate_net_profit_margin(
            pat=pat_val,
            revenue=rev_val,
            pat_page=latest_yr.profit_after_tax.page,
            rev_page=latest_yr.revenue_from_operations.page,
        )

        # 4. Growth (YoY & 3-Year CAGR)
        prev_rev_val: Decimal | None = None
        prev_pat_val: Decimal | None = None
        if prev_yr:
            if prev_yr.revenue_from_operations.value is not None:
                try:
                    n = normalize_to_canonical(
                        prev_yr.revenue_from_operations.value,
                        prev_yr.revenue_from_operations.unit,
                    )
                    if n:
                        prev_rev_val = n.canonical_value
                except Exception:
                    pass

            if prev_yr.profit_after_tax.value is not None:
                try:
                    n = normalize_to_canonical(
                        prev_yr.profit_after_tax.value, prev_yr.profit_after_tax.unit
                    )
                    if n:
                        prev_pat_val = n.canonical_value
                except Exception:
                    pass

        rev_yoy = calculate_yoy_growth(
            current_val=rev_val,
            previous_val=prev_rev_val,
            metric_name="Revenue",
            metric_id="M-REV-YOY",
            curr_page=latest_yr.revenue_from_operations.page,
            prev_page=prev_yr.revenue_from_operations.page if prev_yr else None,
        )

        pat_yoy = calculate_yoy_growth(
            current_val=pat_val,
            previous_val=prev_pat_val,
            metric_name="PAT",
            metric_id="M-PAT-YOY",
            curr_page=latest_yr.profit_after_tax.page,
            prev_page=prev_yr.profit_after_tax.page if prev_yr else None,
        )

        # CAGR: spans oldest fiscal year to latest full year
        # Number of periods is len(years) - 1 (e.g. 3 years -> 2 periods)
        num_periods = len(years) - 1
        oldest_rev_val: Decimal | None = None
        oldest_pat_val: Decimal | None = None

        if oldest_yr and num_periods >= 1:
            if oldest_yr.revenue_from_operations.value is not None:
                try:
                    n = normalize_to_canonical(
                        oldest_yr.revenue_from_operations.value,
                        oldest_yr.revenue_from_operations.unit,
                    )
                    if n:
                        oldest_rev_val = n.canonical_value
                except Exception:
                    pass

            if oldest_yr.profit_after_tax.value is not None:
                try:
                    n = normalize_to_canonical(
                        oldest_yr.profit_after_tax.value,
                        oldest_yr.profit_after_tax.unit,
                    )
                    if n:
                        oldest_pat_val = n.canonical_value
                except Exception:
                    pass

        rev_cagr = calculate_cagr(
            start_val=oldest_rev_val,
            end_val=rev_val,
            num_years=num_periods,
            metric_name="Revenue",
            metric_id="M-REV-CAGR",
            start_page=oldest_yr.revenue_from_operations.page if oldest_yr else None,
            end_page=latest_yr.revenue_from_operations.page,
        )

        pat_cagr = calculate_cagr(
            start_val=oldest_pat_val,
            end_val=pat_val,
            num_years=num_periods,
            metric_name="PAT",
            metric_id="M-PAT-CAGR",
            start_page=oldest_yr.profit_after_tax.page if oldest_yr else None,
            end_page=latest_yr.profit_after_tax.page,
        )

        # 5. Operating cash flow flags
        cf_flags: dict[str, str] = {}
        for y in years:
            if y.cash_flow_from_operations.value is not None:
                try:
                    val = parse_to_decimal(y.cash_flow_from_operations.value)
                    cf_flags[y.period] = "positive" if val >= 0 else "negative"
                except Exception:
                    cf_flags[y.period] = "missing"
            else:
                cf_flags[y.period] = "missing"

        return FinancialHealthMetrics(
            debt_to_equity=debt_to_equity,
            return_on_equity_average=roe_avg,
            return_on_equity_closing=roe_closing,
            stated_ronw=stated_ronw,
            net_profit_margin=npm,
            revenue_growth_yoy=rev_yoy,
            revenue_cagr_3yr=rev_cagr,
            pat_growth_yoy=pat_yoy,
            pat_cagr_3yr=pat_cagr,
            operating_cash_flow_flags=cf_flags,
        )

    def calculate_issue_structure(
        self,
        extraction: ExtractionOutput,
    ) -> IssueStructureMetrics:
        """Calculate OFS share, Fresh Issue share, and Objects category utilization shares."""
        iss = extraction.issue_details

        fresh_val: Decimal | None = None
        ofs_val: Decimal | None = None
        tot_val: Decimal | None = None

        if iss.fresh_issue_amount.value is not None:
            try:
                n = normalize_to_canonical(
                    iss.fresh_issue_amount.value, iss.fresh_issue_amount.unit
                )
                if n:
                    fresh_val = n.canonical_value
            except Exception:
                pass

        if iss.offer_for_sale_amount.value is not None:
            ofs_str = str(iss.offer_for_sale_amount.value).strip().lower()
            if ofs_str in ("nil", "not applicable", "none", "0"):
                ofs_val = Decimal("0")
            else:
                try:
                    n = normalize_to_canonical(
                        iss.offer_for_sale_amount.value, iss.offer_for_sale_amount.unit
                    )
                    if n:
                        ofs_val = n.canonical_value
                except Exception:
                    pass

        if iss.total_issue_size.value is not None:
            try:
                n = normalize_to_canonical(
                    iss.total_issue_size.value, iss.total_issue_size.unit
                )
                if n:
                    tot_val = n.canonical_value
            except Exception:
                pass

        # If total is not directly given but fresh and ofs are known
        if tot_val is None and fresh_val is not None and ofs_val is not None:
            tot_val = fresh_val + ofs_val

        fresh_share = calculate_portion_share(
            portion_val=fresh_val,
            total_val=tot_val,
            name="Fresh Issue Share of Total Issue",
            metric_id="M-SHARE-FRESH",
            portion_page=iss.fresh_issue_amount.page,
            total_page=iss.total_issue_size.page,
        )

        ofs_share = calculate_portion_share(
            portion_val=ofs_val,
            total_val=tot_val,
            name="Offer for Sale (OFS) Share of Total Issue",
            metric_id="M-SHARE-OFS",
            portion_page=iss.offer_for_sale_amount.page,
            total_page=iss.total_issue_size.page,
        )

        # Objects of issue: GCP share
        obj = extraction.objects_of_issue
        gcp_val: Decimal | None = None
        gcp_page: int | None = None
        if obj and obj.general_corporate_purposes_amount.value is not None:
            try:
                n = normalize_to_canonical(
                    obj.general_corporate_purposes_amount.value,
                    obj.general_corporate_purposes_amount.unit,
                )
                if n:
                    gcp_val = n.canonical_value
                    gcp_page = obj.general_corporate_purposes_amount.page
            except Exception:
                pass

        gcp_share = calculate_portion_share(
            portion_val=gcp_val,
            total_val=fresh_val or tot_val,
            name="General Corporate Purposes (GCP) Share of Issue Proceeds",
            metric_id="M-SHARE-GCP",
            portion_page=gcp_page,
            total_page=iss.fresh_issue_amount.page,
        )

        # Category shares
        cat_shares: list[ObjectCategoryShare] = []
        if obj and obj.items:
            for item in obj.items:
                desc = str(item.description.value or "Uncategorized Item")
                item_val: Decimal | None = None
                if item.amount.value is not None:
                    try:
                        n = normalize_to_canonical(item.amount.value, item.amount.unit)
                        if n:
                            item_val = n.canonical_value
                    except Exception:
                        pass

                item_share_res = calculate_portion_share(
                    portion_val=item_val,
                    total_val=fresh_val or tot_val,
                    name=desc,
                    metric_id="M-SHARE-OBJ",
                    portion_page=item.amount.page,
                )

                cat_shares.append(
                    ObjectCategoryShare(
                        category=desc,
                        amount_inr=item_val,
                        share_percent=item_share_res.value,
                        page=item.amount.page,
                    )
                )

        return IssueStructureMetrics(
            fresh_issue_share_percent=fresh_share,
            ofs_share_percent=ofs_share,
            gcp_share_percent=gcp_share,
            category_shares=cat_shares,
        )

    def calculate_peer_comparisons(
        self,
        extraction: ExtractionOutput,
    ) -> PeerComparisonMetrics:
        """Compute median and range summary statistics for listed peers."""
        peers = extraction.peers.peer_list if extraction.peers else []

        pe_vals: list[Decimal | None] = []
        pb_vals: list[Decimal | None] = []
        roe_vals: list[Decimal | None] = []
        raw_list: list[dict[str, Any]] = []

        for p in peers:
            name = str(p.peer_name.value or "Unknown Peer")
            pe_dec: Decimal | None = None
            pb_dec: Decimal | None = None
            roe_dec: Decimal | None = None

            if p.pe_ratio.value is not None:
                with contextlib.suppress(Exception):
                    pe_dec = parse_to_decimal(p.pe_ratio.value)

            if p.pb_ratio.value is not None:
                with contextlib.suppress(Exception):
                    pb_dec = parse_to_decimal(p.pb_ratio.value)

            if p.roe_percent.value is not None:
                with contextlib.suppress(Exception):
                    roe_dec = parse_to_decimal(p.roe_percent.value)

            pe_vals.append(pe_dec)
            pb_vals.append(pb_dec)
            roe_vals.append(roe_dec)

            raw_list.append(
                {
                    "peer_name": name,
                    "pe_ratio": float(pe_dec) if pe_dec is not None else None,
                    "pb_ratio": float(pb_dec) if pb_dec is not None else None,
                    "roe_percent": float(roe_dec) if roe_dec is not None else None,
                    "page": p.peer_name.page,
                }
            )

        return PeerComparisonMetrics(
            pe_summary=compute_peer_summary(pe_vals, "Peer P/E"),
            pb_summary=compute_peer_summary(pb_vals, "Peer P/B"),
            roe_summary=compute_peer_summary(roe_vals, "Peer ROE"),
            raw_peers=raw_list,
        )

    def calculate_all(
        self,
        extraction: ExtractionOutput,
        user_supplied_price: Decimal | None = None,
    ) -> MetricsOutput:
        """Run all formula calculations and build the comprehensive MetricsOutput."""
        # 1. Determine price
        issue_price, price_page, price_raw = self.extract_issue_price(
            extraction, user_supplied_price
        )

        # 2. Financial history
        years = extraction.financials.years if extraction.financials else []
        latest_year = years[0] if years else None

        # 3. Calculate components
        val_metrics = self.calculate_valuation(
            extraction=extraction,
            issue_price=issue_price,
            price_page=price_page,
            price_raw=price_raw,
            latest_year=latest_year,
        )

        health_metrics = self.calculate_financial_health(
            years=years,
        )

        struct_metrics = self.calculate_issue_structure(
            extraction=extraction,
        )

        peer_metrics = self.calculate_peer_comparisons(
            extraction=extraction,
        )

        return MetricsOutput(
            document_id=extraction.document_id,
            valuation=val_metrics,
            financial_health=health_metrics,
            issue_structure=struct_metrics,
            peer_comparison=peer_metrics,
        )

    calculate = calculate_all

    def save(self, output: MetricsOutput, output_dir: Path) -> Path:
        """Persist computed metrics to data/extracted/<doc_id>/metrics.json."""
        target_dir = output_dir / output.document_id
        target_dir.mkdir(parents=True, exist_ok=True)
        file_path = target_dir / "metrics.json"
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(output.model_dump_json(indent=2))
        return file_path
