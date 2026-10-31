"""Data models for computed IPO financial metrics and traceability records."""

from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field

METRICS_SCHEMA_VERSION = "1.0.0"
FORMULA_VERSION = "1.0.0"


class MetricInput(BaseModel):
    """Traceable input data point consumed by a metric formula."""

    field_name: str = Field(..., description="Canonical schema field name")
    raw_value: Any = Field(default=None, description="Value as extracted")
    normalized_value: Decimal | None = Field(
        default=None, description="Normalized canonical Decimal value"
    )
    unit: str | None = Field(default=None, description="Unit of the input")
    page: int | None = Field(default=None, description="Source page citation")


class MetricResult(BaseModel):
    """Calculated metric value with full mathematical and citation provenance."""

    metric_id: str = Field(
        ..., description="Unique metric identifier, e.g. 'M-PE-DILUTED'"
    )
    name: str = Field(..., description="Human-readable title")
    value: Decimal | None = Field(
        default=None,
        description="Calculated result. None if input missing, invalid, or price unavailable.",
    )
    unit: str | None = Field(
        default=None, description="Unit of output, e.g. 'x', '%', 'INR'"
    )
    formula_id: str = Field(..., description="Standardized formula code")
    formula_version: str = Field(default=FORMULA_VERSION)
    inputs_used: list[MetricInput] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    note: str | None = Field(
        default=None, description="Explanatory caveat or omission reason"
    )

    @property
    def inputs(self) -> list[MetricInput]:
        return self.inputs_used


class ValuationMetrics(BaseModel):
    """Valuation multiples at issue price (RHP only or user-specified price)."""

    pe_ratio_diluted: MetricResult
    pe_ratio_basic: MetricResult
    pb_ratio_stated_nav: MetricResult
    pb_ratio_computed_nav: MetricResult
    implied_market_cap: MetricResult


class FinancialHealthMetrics(BaseModel):
    """Capital structure, profitability margins, growth, and cash flow stability."""

    debt_to_equity: MetricResult
    return_on_equity_average: MetricResult
    return_on_equity_closing: MetricResult
    stated_ronw: MetricResult
    net_profit_margin: MetricResult
    revenue_growth_yoy: MetricResult
    revenue_cagr_3yr: MetricResult
    pat_growth_yoy: MetricResult
    pat_cagr_3yr: MetricResult
    operating_cash_flow_flags: dict[str, str] = Field(
        default_factory=dict,
        description="Per-period operating cash flow status: 'positive', 'negative', or 'missing'",
    )


class ObjectCategoryShare(BaseModel):
    """Utilization share for an objects of the issue category."""

    category: str
    amount_inr: Decimal | None
    share_percent: Decimal | None
    page: int | None


class IssueStructureMetrics(BaseModel):
    """Offering composition and proceeds utilization shares."""

    fresh_issue_share_percent: MetricResult
    ofs_share_percent: MetricResult
    gcp_share_percent: MetricResult
    category_shares: list[ObjectCategoryShare] = Field(default_factory=list)

    @property
    def offer_for_sale_share(self) -> MetricResult:
        return self.ofs_share_percent

    @property
    def fresh_issue_share(self) -> MetricResult:
        return self.fresh_issue_share_percent

    @property
    def general_corporate_purposes_share(self) -> MetricResult:
        return self.gcp_share_percent


class PeerSummaryStat(BaseModel):
    """Summary median and range statistics for an industry peer ratio."""

    ratio_name: str
    median: Decimal | None
    min_value: Decimal | None
    max_value: Decimal | None
    valid_peers_count: int
    missing_peers_count: int


class PeerComparisonMetrics(BaseModel):
    """Peer valuation multiples and financial comparison statistics."""

    pe_summary: PeerSummaryStat
    pb_summary: PeerSummaryStat
    roe_summary: PeerSummaryStat
    raw_peers: list[dict[str, Any]] = Field(default_factory=list)


class MetricsOutput(BaseModel):
    """Complete output artifact containing all computed metrics with traceability."""

    document_id: str
    schema_version: str = Field(default=METRICS_SCHEMA_VERSION)
    formula_version: str = Field(default=FORMULA_VERSION)
    valuation: ValuationMetrics
    financial_health: FinancialHealthMetrics
    issue_structure: IssueStructureMetrics
    peer_comparison: PeerComparisonMetrics
