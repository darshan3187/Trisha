"""Models for the switchable five-factor scorecard."""

from typing import Any, Literal

from pydantic import BaseModel, Field

ConcernBand = Literal[
    "lower_concern", "moderate_concern", "higher_concern", "not_enough_data"
]


class FactorScore(BaseModel):
    """Assessment of one of the five core evaluation factors."""

    factor_id: str = Field(
        description="Unique factor identifier: valuation, financial_health, etc."
    )
    name: str = Field(description="Human-readable factor title")
    band: ConcernBand = Field(description="Neutral qualitative concern band")
    reason: str = Field(
        description="Plain-language explanation of how data compares to criteria"
    )
    metrics_used: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Specific metric values backing this assessment",
    )
    flags_used: list[str] = Field(
        default_factory=list,
        description="Identifiers of red flags impacting this factor",
    )
    pages: list[int] = Field(
        default_factory=list, description="Source prospectus pages"
    )


class ScorecardOutput(BaseModel):
    """Output model for the switchable scorecard layer."""

    document_id: str
    scoring_mode: Literal["full", "facts_only"] = Field(
        description="Active scoring mode: 'facts_only' (recommended) or 'full'"
    )
    rules_version: str
    factors: list[FactorScore] | None = Field(
        default=None,
        description="List of evaluated factor bands (omitted in 'facts_only' mode)",
    )
    summary_line: str | None = Field(
        default=None,
        description="Descriptive count summary (omitted in 'facts_only' mode; zero advice verdicts)",
    )
    facts_summary: dict[str, Any] = Field(
        default_factory=dict,
        description="Underlying factual metrics, red flag counts, and citations displayed in all modes",
    )
    disclaimer_key: str = Field(
        default="STANDARD_EDUCATIONAL_DISCLAIMER_V1",
        description="Identifier of statutory disclaimer attached to this output",
    )
