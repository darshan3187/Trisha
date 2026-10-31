"""Deterministic rule-based red flag screening engine."""

import logging
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml

from ipo_pipeline.compliance.wording_guard import WordingGuard
from ipo_pipeline.extraction.schema import ExtractionOutput
from ipo_pipeline.metrics.models import MetricsOutput
from ipo_pipeline.risk.models import RedFlag, RiskEvidence, RiskFlagsOutput
from ipo_pipeline.units import normalize_to_canonical, parse_to_decimal
from ipo_pipeline.validation.models import ValidationOutput

logger = logging.getLogger(__name__)

RULES_VERSION = "1.0.0"


class RedFlagEngine:
    """Executes deterministic rules R-01 through R-12 against extracted, validated, and computed IPO data."""

    def __init__(self, config_path: Path | str | None = None) -> None:
        self.config_path = self._resolve_config_path(config_path)
        self.rules_version = RULES_VERSION
        self.wording_guard = WordingGuard()
        self.rules: dict[str, Any] = {}
        self._load_config()

    def _resolve_config_path(self, user_path: Path | str | None) -> Path:
        if user_path:
            p = Path(user_path)
            if p.exists():
                return p
        candidates = [
            Path("config/risk_rules.yaml"),
            Path("../config/risk_rules.yaml"),
            Path(__file__).resolve().parents[4] / "config" / "risk_rules.yaml",
            Path(__file__).resolve().parents[3] / "config" / "risk_rules.yaml",
        ]
        for c in candidates:
            if c.exists():
                return c
        return Path("config/risk_rules.yaml")

    def _load_config(self) -> None:
        if self.config_path.exists():
            try:
                with open(self.config_path, encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
                    self.rules = data
                    self.rules_version = str(data.get("rules_version", RULES_VERSION))
                    return
            except (yaml.YAMLError, OSError) as e:
                logger.warning(
                    f"Could not load risk rules from {self.config_path}: {e}"
                )

        # Fallback defaults
        self.rules_version = RULES_VERSION
        self.rules = {
            "r01_ofs_share": {
                "attention_threshold": 0.50,
                "high_attention_threshold": 0.80,
            },
            "r02_gcp_share": {
                "attention_threshold": 0.20,
                "high_attention_threshold": 0.25,
            },
            "r03_cash_flow": {
                "min_positive_years_required": 1,
                "consecutive_negative_high_attention": 2,
            },
            "r04_pat_health": {
                "flag_latest_year_loss": True,
                "flag_consecutive_declines": True,
            },
            "r05_debt_to_equity": {
                "attention_threshold": 1.5,
                "high_attention_threshold": 3.0,
            },
            "r06_promoter_pledge": {
                "attention_threshold": 0.01,
                "high_attention_threshold": 0.20,
            },
            "r07_concentration": {
                "single_customer_attention_threshold": 0.30,
                "top_5_customers_attention_threshold": 0.60,
            },
            "r08_rpt_share": {
                "attention_threshold": 0.15,
                "high_attention_threshold": 0.30,
            },
            "r09_litigation": {
                "attention_threshold": 0.10,
                "high_attention_threshold": 0.25,
            },
            "r10_sharp_changes": {"yoy_change_threshold": 1.0},
            "r11_validation_carryover": {"enabled": True},
            "r12_missing_data": {"emit_info_for_missing_checks": True},
        }

    def _create_flag(
        self,
        flag_id: str,
        title: str,
        severity: str,
        explanation: str,
        evidence: list[RiskEvidence],
    ) -> RedFlag:
        """Create a red flag with compliance wording sanitation applied."""
        safe_title, _ = self.wording_guard.sanitize_text(title)
        safe_explanation, _ = self.wording_guard.sanitize_text(explanation)
        return RedFlag(
            id=flag_id,
            title=safe_title,
            severity=severity,  # type: ignore[arg-type]
            explanation=safe_explanation,
            evidence=evidence,
            rule_version=self.rules_version,
        )

    def evaluate(
        self,
        extraction: ExtractionOutput,
        validation: ValidationOutput,
        metrics: MetricsOutput,
    ) -> RiskFlagsOutput:
        """Run all deterministic screening rules R-01 through R-12."""
        flags: list[RedFlag] = []

        # R-01: High Offer for Sale (OFS) share
        self._check_r01_ofs_share(metrics, flags)

        # R-02: Proceeds allocated to General Corporate Purposes (GCP)
        self._check_r02_gcp_share(metrics, flags)

        # R-03: Negative Operating Cash Flow
        self._check_r03_cash_flow(extraction, metrics, flags)

        # R-04: Profit After Tax negative or declining
        self._check_r04_pat_health(extraction, metrics, flags)

        # R-05: Debt relative to Net Worth (D/E)
        self._check_r05_debt_to_equity(metrics, flags)

        # R-06: Promoter Share Pledge
        self._check_r06_promoter_pledge(extraction, flags)

        # R-07: Customer or Supplier Concentration
        self._check_r07_concentration(extraction, flags)

        # R-08: Related Party Transactions relative to Revenue
        self._check_r08_rpt_share(extraction, flags)

        # R-09: Litigation claims relative to Net Worth
        self._check_r09_litigation(extraction, flags)

        # R-10: Sharp YoY fluctuations
        self._check_r10_sharp_changes(metrics, flags)

        # R-11: Data-quality warnings from validation carried over
        self._check_r11_validation_carryover(validation, flags)

        # Count severities
        counts = {"high_attention": 0, "attention": 0, "info": 0}
        for f in flags:
            counts[f.severity] = counts.get(f.severity, 0) + 1

        return RiskFlagsOutput(
            document_id=extraction.document_id,
            rules_version=self.rules_version,
            counts=counts,
            flags=flags,
        )

    # -------------------------------------------------------------------------
    # Individual Rule Checks
    # -------------------------------------------------------------------------

    def _check_r01_ofs_share(
        self, metrics: MetricsOutput, flags: list[RedFlag]
    ) -> None:
        """R-01: High share of the issue is an offer for sale."""
        cfg = self.rules.get("r01_ofs_share", {})
        ofs_metric = metrics.issue_structure.offer_for_sale_share
        if ofs_metric.value is None:
            flags.append(
                self._create_flag(
                    "R-12",
                    "Offer for Sale Share Missing",
                    "info",
                    "Could not evaluate offer for sale share because OFS amount or total issue size is unstated.",
                    [
                        RiskEvidence(
                            field="metrics.issue_structure.offer_for_sale_share",
                            value=None,
                            page=None,
                        )
                    ],
                )
            )
            return

        ofs_val = ofs_metric.value / Decimal("100")  # Convert % to fraction
        high_thresh = Decimal(str(cfg.get("high_attention_threshold", 0.80)))
        att_thresh = Decimal(str(cfg.get("attention_threshold", 0.50)))

        pages = [inp.page for inp in ofs_metric.inputs if inp.page is not None]
        primary_page = pages[0] if pages else None

        if ofs_val >= high_thresh:
            flags.append(
                self._create_flag(
                    "R-01",
                    "High Offer for Sale Component",
                    "high_attention",
                    f"Offer for sale represents {ofs_metric.value:.1f}% of total issue proceeds, "
                    f"exceeding threshold of {high_thresh * 100:.0f}%. Most capital accrues to selling shareholders.",
                    [
                        RiskEvidence(
                            field="offer_for_sale_share",
                            value=float(ofs_metric.value),
                            page=primary_page,
                        )
                    ],
                )
            )
        elif ofs_val >= att_thresh:
            flags.append(
                self._create_flag(
                    "R-01",
                    "Substantial Offer for Sale Component",
                    "attention",
                    f"Offer for sale represents {ofs_metric.value:.1f}% of total issue proceeds, "
                    f"exceeding threshold of {att_thresh * 100:.0f}%.",
                    [
                        RiskEvidence(
                            field="offer_for_sale_share",
                            value=float(ofs_metric.value),
                            page=primary_page,
                        )
                    ],
                )
            )

    def _check_r02_gcp_share(
        self, metrics: MetricsOutput, flags: list[RedFlag]
    ) -> None:
        """R-02: Large share of proceeds allocated to general corporate purposes."""
        cfg = self.rules.get("r02_gcp_share", {})
        gcp_metric = metrics.issue_structure.general_corporate_purposes_share
        if gcp_metric.value is None:
            # GCP might simply be not allocated or zero
            return

        gcp_val = gcp_metric.value / Decimal("100")
        high_thresh = Decimal(str(cfg.get("high_attention_threshold", 0.25)))
        att_thresh = Decimal(str(cfg.get("attention_threshold", 0.20)))

        pages = [inp.page for inp in gcp_metric.inputs if inp.page is not None]
        primary_page = pages[0] if pages else None

        if gcp_val >= high_thresh:
            flags.append(
                self._create_flag(
                    "R-02",
                    "High General Corporate Purposes Allocation",
                    "high_attention",
                    f"General corporate purposes constitutes {gcp_metric.value:.1f}% of fresh issue proceeds, "
                    f"reaching or exceeding SEBI guidance threshold of {high_thresh * 100:.0f}%.",
                    [
                        RiskEvidence(
                            field="gcp_share",
                            value=float(gcp_metric.value),
                            page=primary_page,
                        )
                    ],
                )
            )
        elif gcp_val >= att_thresh:
            flags.append(
                self._create_flag(
                    "R-02",
                    "Elevated General Corporate Purposes Allocation",
                    "attention",
                    f"General corporate purposes constitutes {gcp_metric.value:.1f}% of fresh issue proceeds.",
                    [
                        RiskEvidence(
                            field="gcp_share",
                            value=float(gcp_metric.value),
                            page=primary_page,
                        )
                    ],
                )
            )

    def _check_r03_cash_flow(
        self,
        extraction: ExtractionOutput,
        _metrics: MetricsOutput,
        flags: list[RedFlag],
    ) -> None:
        """R-03: Negative operating cash flow in one or more reported years."""
        if not extraction.financials or not extraction.financials.years:
            flags.append(
                self._create_flag(
                    "R-12",
                    "Cash Flow Data Unavailable",
                    "info",
                    "Could not evaluate cash flow consistency because no fiscal year records were extracted.",
                    [],
                )
            )
            return

        cfo_list: list[tuple[str, Decimal, int | None]] = []
        for y in extraction.financials.years:
            if y.cash_flow_from_operations.value is not None:
                try:
                    dec_val = parse_to_decimal(y.cash_flow_from_operations.value)
                    cfo_list.append(
                        (y.period, dec_val, y.cash_flow_from_operations.page)
                    )
                except Exception:
                    pass

        if not cfo_list:
            flags.append(
                self._create_flag(
                    "R-12",
                    "Operating Cash Flow Missing",
                    "info",
                    "Could not verify operating cash flow because cash flow statements were unstated or unextracted.",
                    [],
                )
            )
            return

        negative_years = [item for item in cfo_list if item[1] < 0]
        cfg = self.rules.get("r03_cash_flow", {})
        consec_high = cfg.get("consecutive_negative_high_attention", 2)

        if len(negative_years) >= consec_high:
            evidence = [
                RiskEvidence(
                    field=f"financials.{item[0]}.cfo",
                    value=float(item[1]),
                    page=item[2],
                )
                for item in negative_years
            ]
            flags.append(
                self._create_flag(
                    "R-03",
                    "Persistent Negative Operating Cash Flow",
                    "high_attention",
                    f"Operating cash flow was negative in {len(negative_years)} reported periods: "
                    f"{', '.join(item[0] for item in negative_years)}. Company relies on financing or reserves.",
                    evidence,
                )
            )
        elif len(negative_years) >= 1:
            evidence = [
                RiskEvidence(
                    field=f"financials.{item[0]}.cfo",
                    value=float(item[1]),
                    page=item[2],
                )
                for item in negative_years
            ]
            flags.append(
                self._create_flag(
                    "R-03",
                    "Negative Operating Cash Flow Detected",
                    "attention",
                    f"Operating cash flow was negative in period(s): {', '.join(item[0] for item in negative_years)}.",
                    evidence,
                )
            )

    def _check_r04_pat_health(
        self,
        extraction: ExtractionOutput,
        _metrics: MetricsOutput,
        flags: list[RedFlag],
    ) -> None:
        """R-04: Profit after tax negative or declining across periods."""
        if not extraction.financials or not extraction.financials.years:
            flags.append(
                self._create_flag(
                    "R-12",
                    "Profit After Tax Data Unavailable",
                    "info",
                    "Could not evaluate earnings profitability because no financial statements were extracted.",
                    [],
                )
            )
            return

        pat_series: list[tuple[str, Decimal, int | None]] = []
        for y in extraction.financials.years:
            if y.profit_after_tax.value is not None:
                try:
                    dec_val = parse_to_decimal(y.profit_after_tax.value)
                    pat_series.append((y.period, dec_val, y.profit_after_tax.page))
                except Exception:
                    pass

        if not pat_series:
            flags.append(
                self._create_flag(
                    "R-12",
                    "Profit After Tax Unstated",
                    "info",
                    "Could not evaluate profitability because profit after tax was not found in financial statements.",
                    [],
                )
            )
            return

        latest_period, latest_pat, latest_page = pat_series[0]
        if latest_pat <= 0:
            flags.append(
                self._create_flag(
                    "R-04",
                    "Net Operational Loss Reported",
                    "high_attention",
                    f"Company reported net loss or zero profit in latest period {latest_period} (PAT: {latest_pat}).",
                    [
                        RiskEvidence(
                            field=f"financials.{latest_period}.pat",
                            value=float(latest_pat),
                            page=latest_page,
                        )
                    ],
                )
            )
            return

        # Check consecutive declines across at least 2 consecutive periods
        if len(pat_series) >= 3:
            p1, p2, p3 = pat_series[0][1], pat_series[1][1], pat_series[2][1]
            if p1 < p2 < p3:
                flags.append(
                    self._create_flag(
                        "R-04",
                        "Consecutive Declining Net Profit",
                        "attention",
                        f"Profit after tax has declined consecutively from {pat_series[2][0]} ({p3}) to "
                        f"{pat_series[1][0]} ({p2}) and {pat_series[0][0]} ({p1}).",
                        [
                            RiskEvidence(
                                field=f"financials.{pat_series[i][0]}.pat",
                                value=float(pat_series[i][1]),
                                page=pat_series[i][2],
                            )
                            for i in range(3)
                        ],
                    )
                )

    def _check_r05_debt_to_equity(
        self, metrics: MetricsOutput, flags: list[RedFlag]
    ) -> None:
        """R-05: High debt relative to net worth."""
        cfg = self.rules.get("r05_debt_to_equity", {})
        de_metric = metrics.financial_health.debt_to_equity
        if de_metric.value is None:
            reason = de_metric.note or "Total borrowings or net worth unstated."
            flags.append(
                self._create_flag(
                    "R-12",
                    "Debt-to-Equity Ratio Missing",
                    "info",
                    f"Could not compute debt-to-equity ratio: {reason}",
                    [],
                )
            )
            return

        high_thresh = Decimal(str(cfg.get("high_attention_threshold", 3.0)))
        att_thresh = Decimal(str(cfg.get("attention_threshold", 1.5)))

        pages = [inp.page for inp in de_metric.inputs if inp.page is not None]
        primary_page = pages[0] if pages else None

        if de_metric.value >= high_thresh:
            flags.append(
                self._create_flag(
                    "R-05",
                    "High Leverage Ratio",
                    "high_attention",
                    f"Debt-to-equity ratio of {de_metric.value:.2f}x exceeds high attention threshold of {high_thresh:.1f}x.",
                    [
                        RiskEvidence(
                            field="debt_to_equity",
                            value=float(de_metric.value),
                            page=primary_page,
                        )
                    ],
                )
            )
        elif de_metric.value >= att_thresh:
            flags.append(
                self._create_flag(
                    "R-05",
                    "Elevated Leverage Ratio",
                    "attention",
                    f"Debt-to-equity ratio is {de_metric.value:.2f}x, exceeding threshold of {att_thresh:.1f}x.",
                    [
                        RiskEvidence(
                            field="debt_to_equity",
                            value=float(de_metric.value),
                            page=primary_page,
                        )
                    ],
                )
            )

    def _check_r06_promoter_pledge(
        self, extraction: ExtractionOutput, flags: list[RedFlag]
    ) -> None:
        """R-06: Promoter shares pledged if stated."""
        prom = extraction.promoters_and_shareholders
        if not prom:
            flags.append(
                self._create_flag(
                    "R-12",
                    "Promoter Shareholding Details Missing",
                    "info",
                    "Promoters and shareholders section was unstated or unextracted.",
                    [],
                )
            )
            return

        # Check if pledge is mentioned in promoters section
        pledged_found = False
        # If schema does not have explicit pledged_percentage, check text/notes or emit R-12
        # Future/current schema check:
        pledged_node = getattr(prom, "pledged_percentage", None)
        if pledged_node and pledged_node.value is not None:
            try:
                pledge_val = parse_to_decimal(pledged_node.value)
                cfg = self.rules.get("r06_promoter_pledge", {})
                high_thresh = Decimal(str(cfg.get("high_attention_threshold", 20.0)))
                att_thresh = Decimal(str(cfg.get("attention_threshold", 1.0)))

                if pledge_val >= high_thresh:
                    flags.append(
                        self._create_flag(
                            "R-06",
                            "Significant Promoter Share Pledge",
                            "high_attention",
                            f"Promoter group has pledged {pledge_val:.1f}% of their equity holding.",
                            [
                                RiskEvidence(
                                    field="promoters.pledged_percentage",
                                    value=float(pledge_val),
                                    page=pledged_node.page,
                                )
                            ],
                        )
                    )
                    pledged_found = True
                elif pledge_val >= att_thresh:
                    flags.append(
                        self._create_flag(
                            "R-06",
                            "Promoter Share Pledge Detected",
                            "attention",
                            f"Promoter group has pledged {pledge_val:.1f}% of their equity holding.",
                            [
                                RiskEvidence(
                                    field="promoters.pledged_percentage",
                                    value=float(pledge_val),
                                    page=pledged_node.page,
                                )
                            ],
                        )
                    )
                    pledged_found = True
            except Exception:
                pass

        if not pledged_found:
            flags.append(
                self._create_flag(
                    "R-12",
                    "Promoter Pledge Unstated",
                    "info",
                    "Promoter share encumbrance/pledge percentage was not explicitly stated in capital structure tables.",
                    [],
                )
            )

    def _check_r07_concentration(
        self, _extraction: ExtractionOutput, flags: list[RedFlag]
    ) -> None:
        """R-07: Customer or supplier concentration (only if explicitly stated with numbers)."""
        # Offer documents rarely put customer concentration in structured summary tables.
        # We only flag if explicitly captured in extracted fields or emit R-12.
        flags.append(
            self._create_flag(
                "R-12",
                "Customer Concentration Unquantified",
                "info",
                "Customer and supplier concentration percentages were not itemized in extracted summary tables.",
                [],
            )
        )

    def _check_r08_rpt_share(
        self, extraction: ExtractionOutput, flags: list[RedFlag]
    ) -> None:
        """R-08: Related party transactions relative to revenue."""
        rpt = extraction.related_party_transactions
        if (
            not rpt
            or rpt.total_amount.value is None
            or not extraction.financials
            or not extraction.financials.years
        ):
            flags.append(
                self._create_flag(
                    "R-12",
                    "Related Party Transactions Unquantified",
                    "info",
                    "Material related party transaction figures or operational revenue were unstated.",
                    [],
                )
            )
            return

        latest_yr = extraction.financials.years[0]
        if latest_yr.revenue_from_operations.value is None:
            flags.append(
                self._create_flag(
                    "R-12",
                    "Revenue Missing for RPT Comparison",
                    "info",
                    "Could not compare RPT against top-line revenue because latest year revenue was missing.",
                    [],
                )
            )
            return

        # Check quantifiable RPT total
        total_rpt = Decimal("0")
        rpt_pages: list[int] = []
        if rpt.total_amount and rpt.total_amount.value is not None:
            try:
                norm = normalize_to_canonical(
                    rpt.total_amount.value, rpt.total_amount.unit
                )
                if norm:
                    total_rpt = norm.canonical_value
                    if rpt.total_amount.page:
                        rpt_pages.append(rpt.total_amount.page)
            except Exception:
                pass

        if total_rpt <= 0:
            flags.append(
                self._create_flag(
                    "R-12",
                    "RPT Amounts Unquantified",
                    "info",
                    "Related party transaction amounts were not numerically specified in extraction tables.",
                    [],
                )
            )
            return

        norm_rev = normalize_to_canonical(
            latest_yr.revenue_from_operations.value,
            latest_yr.revenue_from_operations.unit,
        )
        if not norm_rev or norm_rev.canonical_value <= 0:
            return

        rpt_ratio = total_rpt / norm_rev.canonical_value
        cfg = self.rules.get("r08_rpt_share", {})
        high_thresh = Decimal(str(cfg.get("high_attention_threshold", 0.30)))
        att_thresh = Decimal(str(cfg.get("attention_threshold", 0.15)))

        page = rpt_pages[0] if rpt_pages else None
        if rpt_ratio >= high_thresh:
            flags.append(
                self._create_flag(
                    "R-08",
                    "Substantial Related Party Transactions",
                    "high_attention",
                    f"Aggregate related party transactions represent {rpt_ratio * 100:.1f}% of annual revenue, "
                    f"exceeding threshold of {high_thresh * 100:.0f}%.",
                    [
                        RiskEvidence(
                            field="related_party_transactions",
                            value=float(total_rpt),
                            page=page,
                        )
                    ],
                )
            )
        elif rpt_ratio >= att_thresh:
            flags.append(
                self._create_flag(
                    "R-08",
                    "Elevated Related Party Transactions",
                    "attention",
                    f"Aggregate related party transactions represent {rpt_ratio * 100:.1f}% of annual revenue.",
                    [
                        RiskEvidence(
                            field="related_party_transactions",
                            value=float(total_rpt),
                            page=page,
                        )
                    ],
                )
            )

    def _check_r09_litigation(
        self, extraction: ExtractionOutput, flags: list[RedFlag]
    ) -> None:
        """R-09: Litigation amounts large relative to net worth."""
        lit = extraction.litigation
        if (
            not lit
            or (lit.total_amount.value is None and not lit.items)
            or not extraction.financials
            or not extraction.financials.years
        ):
            flags.append(
                self._create_flag(
                    "R-12",
                    "Litigation Claims Unquantified",
                    "info",
                    "Outstanding litigation amounts or net worth figures were unstated.",
                    [],
                )
            )
            return

        latest_yr = extraction.financials.years[0]
        if latest_yr.net_worth.value is None:
            flags.append(
                self._create_flag(
                    "R-12",
                    "Net Worth Missing for Litigation Comparison",
                    "info",
                    "Net worth was not found; could not evaluate litigation materiality.",
                    [],
                )
            )
            return

        # Sum litigation claims if quantified
        total_claims = Decimal("0")
        lit_pages: list[int] = []
        if lit.total_amount and lit.total_amount.value is not None:
            try:
                norm = normalize_to_canonical(
                    lit.total_amount.value, lit.total_amount.unit
                )
                if norm:
                    total_claims = norm.canonical_value
                    if lit.total_amount.page:
                        lit_pages.append(lit.total_amount.page)
            except Exception:
                pass
        elif lit.items:
            for item in lit.items:
                if item.aggregate_amount and item.aggregate_amount.value is not None:
                    try:
                        norm = normalize_to_canonical(
                            item.aggregate_amount.value, item.aggregate_amount.unit
                        )
                        if norm:
                            total_claims += norm.canonical_value
                            if item.aggregate_amount.page:
                                lit_pages.append(item.aggregate_amount.page)
                    except Exception:
                        pass

        if total_claims <= 0:
            flags.append(
                self._create_flag(
                    "R-12",
                    "Litigation Amounts Unquantified",
                    "info",
                    "Material litigation claims were not numerically specified in extraction tables.",
                    [],
                )
            )
            return

        norm_nw = normalize_to_canonical(
            latest_yr.net_worth.value, latest_yr.net_worth.unit
        )
        if not norm_nw or norm_nw.canonical_value <= 0:
            return

        lit_ratio = total_claims / norm_nw.canonical_value
        cfg = self.rules.get("r09_litigation", {})
        high_thresh = Decimal(str(cfg.get("high_attention_threshold", 0.25)))
        att_thresh = Decimal(str(cfg.get("attention_threshold", 0.10)))

        page = lit_pages[0] if lit_pages else None
        if lit_ratio >= high_thresh:
            flags.append(
                self._create_flag(
                    "R-09",
                    "Substantial Outstanding Litigation Claims",
                    "high_attention",
                    f"Aggregate quantified legal claims ({total_claims:,.0f} INR) represent {lit_ratio * 100:.1f}% "
                    f"of net worth, exceeding materiality threshold of {high_thresh * 100:.0f}%.",
                    [
                        RiskEvidence(
                            field="litigation_claims",
                            value=float(total_claims),
                            page=page,
                        )
                    ],
                )
            )
        elif lit_ratio >= att_thresh:
            flags.append(
                self._create_flag(
                    "R-09",
                    "Elevated Litigation Claims",
                    "attention",
                    f"Aggregate quantified legal claims represent {lit_ratio * 100:.1f}% of net worth.",
                    [
                        RiskEvidence(
                            field="litigation_claims",
                            value=float(total_claims),
                            page=page,
                        )
                    ],
                )
            )

    def _check_r10_sharp_changes(
        self, metrics: MetricsOutput, flags: list[RedFlag]
    ) -> None:
        """R-10: Sharp year-over-year changes in key figures."""
        rev_growth = metrics.financial_health.revenue_growth_yoy
        cfg = self.rules.get("r10_sharp_changes", {})
        jump_thresh = Decimal(str(cfg.get("yoy_change_threshold", 1.0))) * Decimal(
            "100"
        )  # 100%

        if rev_growth.value is not None:
            if abs(rev_growth.value) >= jump_thresh:
                flags.append(
                    self._create_flag(
                        "R-10",
                        "Substantial Year-over-Year Revenue Fluctuation",
                        "attention",
                        f"Operational revenue shifted by {rev_growth.value:.1f}% YoY, exceeding "
                        f"informational threshold of {jump_thresh:.0f}%.",
                        [
                            RiskEvidence(
                                field="revenue_growth_yoy",
                                value=float(rev_growth.value),
                                page=None,
                            )
                        ],
                    )
                )
        else:
            flags.append(
                self._create_flag(
                    "R-12",
                    "YoY Growth Uncomputed",
                    "info",
                    "Could not compute year-over-year revenue growth due to missing prior-year financial statements.",
                    [],
                )
            )

    def _check_r11_validation_carryover(
        self,
        validation: ValidationOutput,
        flags: list[RedFlag],
    ) -> None:
        """R-11: Carry forward validation data-quality warnings."""
        if not self.rules.get("r11_validation_carryover", {}).get("enabled", True):
            return

        for issue in validation.issues:
            if issue.severity in ("warning", "error"):
                page = issue.pages[0] if issue.pages else None
                flags.append(
                    self._create_flag(
                        "R-11",
                        f"Data Validation Notice ({issue.id})",
                        "attention"
                        if issue.severity == "warning"
                        else "high_attention",
                        f"Validation issue {issue.id} carried forward: {issue.message}",
                        [
                            RiskEvidence(
                                field=",".join(issue.affected_fields),
                                value=issue.id,
                                page=page,
                            )
                        ],
                    )
                )
