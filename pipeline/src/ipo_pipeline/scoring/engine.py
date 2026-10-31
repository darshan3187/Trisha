"""Deterministic, switchable five-factor scorecard evaluation engine."""

import contextlib
import logging
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

import yaml

from ipo_pipeline.compliance.wording_guard import WordingGuard
from ipo_pipeline.extraction.schema import ExtractionOutput
from ipo_pipeline.metrics.models import MetricsOutput
from ipo_pipeline.risk.models import RiskFlagsOutput
from ipo_pipeline.scoring.models import ConcernBand, FactorScore, ScorecardOutput
from ipo_pipeline.units import parse_to_decimal

logger = logging.getLogger(__name__)

SCORING_RULES_VERSION = "1.0.0"


class ScorecardEngine:
    """Computes five-factor qualitative concern bands with switchable mode enforcement."""

    def __init__(
        self,
        config_path: Path | str | None = None,
        scoring_mode: Literal["full", "facts_only"] | None = None,
    ) -> None:
        self.config_path = self._resolve_config_path(config_path)
        self.rules_version = SCORING_RULES_VERSION
        self.wording_guard = WordingGuard()
        self.rules: dict[str, Any] = {}
        self._load_config()

        # If user explicitly passed scoring_mode, override config
        if scoring_mode:
            self.scoring_mode: Literal["full", "facts_only"] = scoring_mode
        else:
            self.scoring_mode = self.rules.get("scoring_mode", "facts_only")

    def _resolve_config_path(self, user_path: Path | str | None) -> Path:
        if user_path:
            p = Path(user_path)
            if p.exists():
                return p
        candidates = [
            Path("config/scoring_rules.yaml"),
            Path("../config/scoring_rules.yaml"),
            Path(__file__).resolve().parents[4] / "config" / "scoring_rules.yaml",
            Path(__file__).resolve().parents[3] / "config" / "scoring_rules.yaml",
        ]
        for c in candidates:
            if c.exists():
                return c
        return Path("config/scoring_rules.yaml")

    def _load_config(self) -> None:
        if self.config_path.exists():
            try:
                with open(self.config_path, encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
                    self.rules = data
                    self.rules_version = str(
                        data.get("rules_version", SCORING_RULES_VERSION)
                    )
                    return
            except (yaml.YAMLError, OSError) as e:
                logger.warning(
                    f"Could not load scoring rules from {self.config_path}: {e}"
                )

        # Default fallback
        self.rules_version = SCORING_RULES_VERSION
        self.rules = {"scoring_mode": "facts_only"}

    def _create_factor_score(
        self,
        factor_id: str,
        name: str,
        band: ConcernBand,
        reason: str,
        metrics_used: list[dict[str, Any]],
        flags_used: list[str],
        pages: list[int],
    ) -> FactorScore:
        safe_reason, _ = self.wording_guard.sanitize_text(reason)
        return FactorScore(
            factor_id=factor_id,
            name=name,
            band=band,
            reason=safe_reason,
            metrics_used=metrics_used,
            flags_used=flags_used,
            pages=sorted(set(pages)),
        )

    def evaluate(
        self,
        extraction: ExtractionOutput,
        metrics: MetricsOutput,
        flags: RiskFlagsOutput,
    ) -> ScorecardOutput:
        """Evaluate five-factor scorecard respecting active SCORING_MODE."""
        # 1. Compile factual summary available in all modes
        facts_summary = self._build_facts_summary(extraction, metrics, flags)

        if self.scoring_mode == "facts_only":
            return ScorecardOutput(
                document_id=extraction.document_id,
                scoring_mode="facts_only",
                rules_version=self.rules_version,
                factors=None,
                summary_line=None,
                facts_summary=facts_summary,
                disclaimer_key="STANDARD_EDUCATIONAL_DISCLAIMER_V1",
            )

        # 2. In full mode: evaluate all five factors
        f_val = self._evaluate_valuation(metrics)
        f_hlth = self._evaluate_financial_health(metrics)
        f_fund = self._evaluate_use_of_funds(metrics)
        f_risk = self._evaluate_risk_flags(flags)
        f_struc = self._evaluate_issue_structure(extraction, metrics)

        factors = [f_val, f_hlth, f_fund, f_risk, f_struc]

        # 3. Formulate neutral descriptive summary line (zero verdicts)
        summary_line = self._build_summary_line(factors)

        return ScorecardOutput(
            document_id=extraction.document_id,
            scoring_mode="full",
            rules_version=self.rules_version,
            factors=factors,
            summary_line=summary_line,
            facts_summary=facts_summary,
            disclaimer_key="STANDARD_EDUCATIONAL_DISCLAIMER_V1",
        )

    def _build_summary_line(self, factors: list[FactorScore]) -> str:
        """Formulate a purely descriptive count summary line without scores or verdicts."""
        band_counts: dict[str, int] = {}
        for f in factors:
            band_counts[f.band] = band_counts.get(f.band, 0) + 1

        eval_count = len(factors) - band_counts.get("not_enough_data", 0)
        higher = band_counts.get("higher_concern", 0)
        moderate = band_counts.get("moderate_concern", 0)
        lower = band_counts.get("lower_concern", 0)
        missing = band_counts.get("not_enough_data", 0)

        parts = [
            f"{eval_count} of {len(factors)} factors evaluated with sufficient data."
        ]
        if higher > 0:
            parts.append(f"{higher} indicate higher concern against criteria.")
        if moderate > 0:
            parts.append(f"{moderate} indicate moderate concern.")
        if lower > 0:
            parts.append(f"{lower} indicate lower concern.")
        if missing > 0:
            parts.append(
                f"{missing} factor(s) lacked required pricing or operational figures."
            )

        raw_line = " ".join(parts)
        safe_line, _ = self.wording_guard.sanitize_text(raw_line)
        return safe_line

    def _build_facts_summary(
        self,
        extraction: ExtractionOutput,
        metrics: MetricsOutput,
        flags: RiskFlagsOutput,
    ) -> dict[str, Any]:
        """Assemble factual indicators and flag counts for transparent display."""
        val = metrics.valuation
        health = metrics.financial_health
        struct = metrics.issue_structure

        return {
            "company_name": extraction.company_basics.name.value,
            "document_type": extraction.document_type,
            "valuation": {
                "pe_ratio_diluted": float(val.pe_ratio_diluted.value)
                if val.pe_ratio_diluted.value is not None
                else None,
                "pb_ratio_stated": float(val.pb_ratio_stated_nav.value)
                if val.pb_ratio_stated_nav.value is not None
                else None,
                "implied_market_cap_inr": float(val.implied_market_cap.value)
                if val.implied_market_cap.value is not None
                else None,
            },
            "financial_health": {
                "debt_to_equity": float(health.debt_to_equity.value)
                if health.debt_to_equity.value is not None
                else None,
                "roe_percent": float(health.return_on_equity_closing.value)
                if health.return_on_equity_closing.value is not None
                else None,
                "net_profit_margin_percent": float(health.net_profit_margin.value)
                if health.net_profit_margin.value is not None
                else None,
                "cfo_stability": health.operating_cash_flow_flags,
            },
            "issue_structure": {
                "fresh_issue_share_percent": float(struct.fresh_issue_share.value)
                if struct.fresh_issue_share.value is not None
                else None,
                "offer_for_sale_share_percent": float(struct.offer_for_sale_share.value)
                if struct.offer_for_sale_share.value is not None
                else None,
                "gcp_share_percent": float(
                    struct.general_corporate_purposes_share.value
                )
                if struct.general_corporate_purposes_share.value is not None
                else None,
            },
            "red_flags": {
                "high_attention_count": flags.counts.get("high_attention", 0),
                "attention_count": flags.counts.get("attention", 0),
                "info_count": flags.counts.get("info", 0),
            },
        }

    # -------------------------------------------------------------------------
    # Factor Evaluation Logic
    # -------------------------------------------------------------------------

    def _evaluate_valuation(self, metrics: MetricsOutput) -> FactorScore:
        val = metrics.valuation
        pe_metric = val.pe_ratio_diluted
        pb_metric = val.pb_ratio_stated_nav
        peer_pe = metrics.peer_comparison.pe_summary

        pages: list[int] = []
        for inp in pe_metric.inputs + pb_metric.inputs:
            if inp.page is not None:
                pages.append(inp.page)

        # DRHP without price: MUST be not_enough_data
        if pe_metric.value is None and pb_metric.value is None:
            return self._create_factor_score(
                "valuation",
                "Valuation Assessment",
                "not_enough_data",
                "No issue price or price band is established (common in DRHP filings). Valuation cannot be evaluated.",
                [],
                [],
                pages,
            )

        metrics_used = [
            {
                "name": "P/E (Diluted)",
                "value": float(pe_metric.value) if pe_metric.value else None,
            },
            {
                "name": "P/B (Stated NAV)",
                "value": float(pb_metric.value) if pb_metric.value else None,
            },
        ]
        if peer_pe and peer_pe.median is not None:
            metrics_used.append(
                {"name": "Peer Median P/E", "value": float(peer_pe.median)}
            )

        cfg = self.rules.get("valuation", {})
        high_prem = Decimal(str(cfg.get("pe_peer_premium_higher_concern", 1.30)))
        low_disc = Decimal(str(cfg.get("pe_peer_discount_lower_concern", 0.90)))

        # Compare with peer median if available
        if pe_metric.value and peer_pe and peer_pe.median and peer_pe.median > 0:
            pe_ratio = pe_metric.value / peer_pe.median
            if pe_ratio >= high_prem:
                return self._create_factor_score(
                    "valuation",
                    "Valuation Assessment",
                    "higher_concern",
                    f"P/E ratio of {pe_metric.value:.1f}x trades at a premium ({pe_ratio * 100:.0f}%) "
                    f"relative to disclosed peer median of {peer_pe.median:.1f}x.",
                    metrics_used,
                    [],
                    pages,
                )
            if pe_ratio <= low_disc:
                return self._create_factor_score(
                    "valuation",
                    "Valuation Assessment",
                    "lower_concern",
                    f"P/E ratio of {pe_metric.value:.1f}x trades at a discount ({pe_ratio * 100:.0f}%) "
                    f"relative to disclosed peer median of {peer_pe.median:.1f}x.",
                    metrics_used,
                    [],
                    pages,
                )
            return self._create_factor_score(
                "valuation",
                "Valuation Assessment",
                "moderate_concern",
                f"P/E ratio of {pe_metric.value:.1f}x is generally aligned with disclosed peer median of {peer_pe.median:.1f}x.",
                metrics_used,
                [],
                pages,
            )

        # Fallback to P/B when peer P/E is absent
        pb_high = Decimal(str(cfg.get("pb_absolute_higher_concern", 8.0)))
        pb_low = Decimal(str(cfg.get("pb_absolute_lower_concern", 3.0)))
        if pb_metric.value is not None:
            if pb_metric.value >= pb_high:
                return self._create_factor_score(
                    "valuation",
                    "Valuation Assessment",
                    "higher_concern",
                    f"P/B ratio of {pb_metric.value:.1f}x indicates elevated multiple over net asset value.",
                    metrics_used,
                    [],
                    pages,
                )
            if pb_metric.value <= pb_low:
                return self._create_factor_score(
                    "valuation",
                    "Valuation Assessment",
                    "lower_concern",
                    f"P/B ratio of {pb_metric.value:.1f}x indicates modest multiple over stated net asset value.",
                    metrics_used,
                    [],
                    pages,
                )

        return self._create_factor_score(
            "valuation",
            "Valuation Assessment",
            "moderate_concern",
            "Valuation metrics show intermediate multiples against defined screening parameters.",
            metrics_used,
            [],
            pages,
        )

    def _evaluate_financial_health(self, metrics: MetricsOutput) -> FactorScore:
        hlth = metrics.financial_health
        de_metric = hlth.debt_to_equity
        roe_metric = hlth.return_on_equity_closing
        npm_metric = hlth.net_profit_margin

        pages: list[int] = []
        for inp in de_metric.inputs + roe_metric.inputs + npm_metric.inputs:
            if inp.page is not None:
                pages.append(inp.page)

        metrics_used = [
            {
                "name": "Debt-to-Equity",
                "value": float(de_metric.value)
                if de_metric.value is not None
                else None,
            },
            {
                "name": "Return on Equity",
                "value": float(roe_metric.value)
                if roe_metric.value is not None
                else None,
            },
            {
                "name": "Net Profit Margin",
                "value": float(npm_metric.value)
                if npm_metric.value is not None
                else None,
            },
        ]

        cfg = self.rules.get("financial_health", {})
        de_high = Decimal(str(cfg.get("debt_to_equity_higher_concern", 2.5)))
        de_low = Decimal(str(cfg.get("debt_to_equity_lower_concern", 1.0)))
        roe_low = Decimal(str(cfg.get("roe_lower_concern", 15.0)))
        npm_low = Decimal(str(cfg.get("net_profit_margin_lower_concern", 10.0)))

        # Higher concern check: operating loss or high leverage
        if (npm_metric.value is not None and npm_metric.value <= 0) or (
            de_metric.value is not None and de_metric.value >= de_high
        ):
            reasons = []
            if npm_metric.value is not None and npm_metric.value <= 0:
                reasons.append(
                    f"Net profit margin is non-positive ({npm_metric.value:.1f}%)"
                )
            if de_metric.value is not None and de_metric.value >= de_high:
                reasons.append(
                    f"Debt-to-equity ({de_metric.value:.2f}x) exceeds {de_high:.1f}x"
                )
            return self._create_factor_score(
                "financial_health",
                "Financial Health & Profitability",
                "higher_concern",
                "; ".join(reasons) + ".",
                metrics_used,
                ["R-04" if npm_metric.value and npm_metric.value <= 0 else "R-05"],
                pages,
            )

        # Lower concern check: modest debt and solid margins
        if (
            de_metric.value is not None
            and de_metric.value <= de_low
            and roe_metric.value is not None
            and roe_metric.value >= roe_low
            and npm_metric.value is not None
            and npm_metric.value >= npm_low
        ):
            return self._create_factor_score(
                "financial_health",
                "Financial Health & Profitability",
                "lower_concern",
                f"Modest leverage (D/E: {de_metric.value:.2f}x) combined with sound profitability "
                f"(ROE: {roe_metric.value:.1f}%, NPM: {npm_metric.value:.1f}%).",
                metrics_used,
                [],
                pages,
            )

        # Check if enough data exists
        if (
            de_metric.value is None
            and roe_metric.value is None
            and npm_metric.value is None
        ):
            return self._create_factor_score(
                "financial_health",
                "Financial Health & Profitability",
                "not_enough_data",
                "Key financial health ratios could not be calculated due to missing statement figures.",
                metrics_used,
                [],
                pages,
            )

        return self._create_factor_score(
            "financial_health",
            "Financial Health & Profitability",
            "moderate_concern",
            "Financial health and margin metrics demonstrate moderate operational stability.",
            metrics_used,
            [],
            pages,
        )

    def _evaluate_use_of_funds(self, metrics: MetricsOutput) -> FactorScore:
        struct = metrics.issue_structure
        fresh_metric = struct.fresh_issue_share
        gcp_metric = struct.general_corporate_purposes_share

        pages: list[int] = []
        for inp in fresh_metric.inputs + gcp_metric.inputs:
            if inp.page is not None:
                pages.append(inp.page)

        metrics_used = [
            {
                "name": "Fresh Issue Share",
                "value": float(fresh_metric.value)
                if fresh_metric.value is not None
                else None,
            },
            {
                "name": "GCP Share",
                "value": float(gcp_metric.value)
                if gcp_metric.value is not None
                else None,
            },
        ]

        cfg = self.rules.get("use_of_funds", {})
        fresh_low = Decimal(
            str(cfg.get("fresh_issue_share_lower_concern", 0.70))
        ) * Decimal("100")
        fresh_high = Decimal(
            str(cfg.get("fresh_issue_share_higher_concern", 0.30))
        ) * Decimal("100")
        gcp_high = Decimal(str(cfg.get("gcp_share_higher_concern", 0.20))) * Decimal(
            "100"
        )

        if (fresh_metric.value is not None and fresh_metric.value <= fresh_high) or (
            gcp_metric.value is not None and gcp_metric.value >= gcp_high
        ):
            reasons = []
            flags_used = []
            if fresh_metric.value is not None and fresh_metric.value <= fresh_high:
                reasons.append(
                    f"Fresh issue comprises only {fresh_metric.value:.1f}% of proceeds"
                )
                flags_used.append("R-01")
            if gcp_metric.value is not None and gcp_metric.value >= gcp_high:
                reasons.append(
                    f"General corporate purposes constitutes {gcp_metric.value:.1f}% of fresh issue"
                )
                flags_used.append("R-02")
            return self._create_factor_score(
                "use_of_funds",
                "Use of Funds & Growth Investment",
                "higher_concern",
                "; ".join(reasons) + ".",
                metrics_used,
                flags_used,
                pages,
            )

        if fresh_metric.value is not None and fresh_metric.value >= fresh_low:
            return self._create_factor_score(
                "use_of_funds",
                "Use of Funds & Growth Investment",
                "lower_concern",
                f"Fresh capital represents {fresh_metric.value:.1f}% of total proceeds, directing majority capital to entity expansion.",
                metrics_used,
                [],
                pages,
            )

        if fresh_metric.value is None:
            return self._create_factor_score(
                "use_of_funds",
                "Use of Funds & Growth Investment",
                "not_enough_data",
                "Offer proceeds breakdown could not be determined from extracted objects of issue.",
                metrics_used,
                [],
                pages,
            )

        return self._create_factor_score(
            "use_of_funds",
            "Use of Funds & Growth Investment",
            "moderate_concern",
            f"Offer structure reflects a balanced allocation between fresh capital ({fresh_metric.value:.1f}%) and existing shareholder liquidity.",
            metrics_used,
            [],
            pages,
        )

    def _evaluate_risk_flags(self, flags: RiskFlagsOutput) -> FactorScore:
        high_cnt = flags.counts.get("high_attention", 0)
        att_cnt = flags.counts.get("attention", 0)
        total_flags = high_cnt + att_cnt

        flag_ids = [
            f.id for f in flags.flags if f.severity in ("high_attention", "attention")
        ]
        flag_pages = [
            ev.page for f in flags.flags for ev in f.evidence if ev.page is not None
        ]

        cfg = self.rules.get("risk_flags", {})
        min_high = cfg.get("min_high_attention_higher_concern", 2)
        min_total = cfg.get("min_total_flags_higher_concern", 5)

        metrics_used = [
            {"name": "High Attention Flags", "value": high_cnt},
            {"name": "Attention Flags", "value": att_cnt},
        ]

        if high_cnt >= min_high or total_flags >= min_total:
            return self._create_factor_score(
                "risk_flags",
                "Operational & Governance Risk Flags",
                "higher_concern",
                f"Multiple attention notices raised ({high_cnt} high attention, {att_cnt} attention) "
                f"across financial health, cash flows, or structure.",
                metrics_used,
                flag_ids,
                flag_pages,
            )

        if high_cnt == 0 and att_cnt <= cfg.get("max_attention_lower_concern", 2):
            return self._create_factor_score(
                "risk_flags",
                "Operational & Governance Risk Flags",
                "lower_concern",
                f"Minimal rule-based screening notices raised ({att_cnt} attention notices, 0 high attention).",
                metrics_used,
                flag_ids,
                flag_pages,
            )

        return self._create_factor_score(
            "risk_flags",
            "Operational & Governance Risk Flags",
            "moderate_concern",
            f"Moderate volume of screening notices identified ({high_cnt} high attention, {att_cnt} attention).",
            metrics_used,
            flag_ids,
            flag_pages,
        )

    def _evaluate_issue_structure(
        self,
        extraction: ExtractionOutput,
        metrics: MetricsOutput,
    ) -> FactorScore:
        prom = extraction.promoters_and_shareholders
        ofs_metric = metrics.issue_structure.offer_for_sale_share

        pages: list[int] = []
        if prom and prom.promoter_holding_post_issue.page:
            pages.append(prom.promoter_holding_post_issue.page)
        for inp in ofs_metric.inputs:
            if inp.page:
                pages.append(inp.page)

        prom_post_val: Decimal | None = None
        if prom and prom.promoter_holding_post_issue.value is not None:
            with contextlib.suppress(Exception):
                prom_post_val = parse_to_decimal(prom.promoter_holding_post_issue.value)

        metrics_used = [
            {
                "name": "Promoter Holding Post-Issue",
                "value": float(prom_post_val) if prom_post_val is not None else None,
            },
            {
                "name": "OFS Share",
                "value": float(ofs_metric.value)
                if ofs_metric.value is not None
                else None,
            },
        ]

        if prom_post_val is None:
            return self._create_factor_score(
                "issue_structure",
                "Issue Structure & Promoter Retention",
                "not_enough_data",
                "Post-issue promoter shareholding percentage was not explicitly stated in capital structure disclosures.",
                metrics_used,
                [],
                pages,
            )

        cfg = self.rules.get("issue_structure", {})
        prom_low = Decimal(str(cfg.get("promoter_post_lower_concern", 0.50))) * Decimal(
            "100"
        )
        prom_high = Decimal(
            str(cfg.get("promoter_post_higher_concern", 0.26))
        ) * Decimal("100")
        ofs_high = Decimal(str(cfg.get("ofs_share_higher_concern", 0.75))) * Decimal(
            "100"
        )

        if prom_post_val < prom_high or (
            ofs_metric.value and ofs_metric.value >= ofs_high
        ):
            reasons = []
            if prom_post_val < prom_high:
                reasons.append(
                    f"Post-issue promoter holding ({prom_post_val:.1f}%) is below 26% (loss of negative control threshold)"
                )
            if ofs_metric.value and ofs_metric.value >= ofs_high:
                reasons.append(
                    f"High secondary liquidity share ({ofs_metric.value:.1f}% OFS)"
                )
            return self._create_factor_score(
                "issue_structure",
                "Issue Structure & Promoter Retention",
                "higher_concern",
                "; ".join(reasons) + ".",
                metrics_used,
                ["R-01"] if ofs_metric.value and ofs_metric.value >= ofs_high else [],
                pages,
            )

        if prom_post_val >= prom_low and (
            ofs_metric.value is None or ofs_metric.value <= Decimal("50.0")
        ):
            return self._create_factor_score(
                "issue_structure",
                "Issue Structure & Promoter Retention",
                "lower_concern",
                f"Promoter group retains majority equity ({prom_post_val:.1f}%) post-issue.",
                metrics_used,
                [],
                pages,
            )

        return self._create_factor_score(
            "issue_structure",
            "Issue Structure & Promoter Retention",
            "moderate_concern",
            f"Promoter group maintains {prom_post_val:.1f}% equity stake post-offering.",
            metrics_used,
            [],
            pages,
        )
