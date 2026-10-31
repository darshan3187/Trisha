"""IPO metrics computation package exposing formulas, models, and calculation pipeline."""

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
from ipo_pipeline.metrics.models import (
    FORMULA_VERSION,
    METRICS_SCHEMA_VERSION,
    FinancialHealthMetrics,
    IssueStructureMetrics,
    MetricInput,
    MetricResult,
    MetricsOutput,
    PeerComparisonMetrics,
    PeerSummaryStat,
    ValuationMetrics,
)

__all__ = [
    "MetricsCalculator",
    "MetricsOutput",
    "MetricResult",
    "MetricInput",
    "ValuationMetrics",
    "FinancialHealthMetrics",
    "IssueStructureMetrics",
    "PeerComparisonMetrics",
    "PeerSummaryStat",
    "METRICS_SCHEMA_VERSION",
    "FORMULA_VERSION",
    "calculate_pe_ratio",
    "calculate_pb_ratio",
    "calculate_implied_market_cap",
    "calculate_debt_to_equity",
    "calculate_return_on_equity",
    "calculate_net_profit_margin",
    "calculate_yoy_growth",
    "calculate_cagr",
    "calculate_portion_share",
    "compute_peer_summary",
]
