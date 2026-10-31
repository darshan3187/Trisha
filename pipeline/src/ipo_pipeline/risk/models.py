"""Data models for deterministic red flags and structured LLM risk reviews."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class RiskEvidence(BaseModel):
    """Specific factual evidence supporting a red flag."""

    field: str = Field(description="Name or path of the input field")
    value: Any = Field(description="Value extracted or computed")
    page: int | None = Field(default=None, description="Prospectus source page number")
    description: str | None = Field(
        default=None, description="Contextual note regarding this value"
    )


class RedFlag(BaseModel):
    """A deterministic, rule-based screening flag."""

    id: str = Field(description="Flag identifier (R-01 through R-12)")
    title: str = Field(description="Neutral, plain-language title of the flag")
    severity: Literal["info", "attention", "high_attention"] = Field(
        description="Flag severity level"
    )
    explanation: str = Field(description="Plain-language reason for the flag")
    evidence: list[RiskEvidence] = Field(
        default_factory=list, description="Factual evidence backing the flag"
    )
    rule_version: str = Field(description="Version of the risk rules evaluated")


class RiskFlagsOutput(BaseModel):
    """Aggregated output of rule-based red flag screening."""

    document_id: str
    rules_version: str
    counts: dict[str, int] = Field(
        description="Counts by severity: high_attention, attention, info"
    )
    flags: list[RedFlag] = Field(default_factory=list)


class RiskThemeItem(BaseModel):
    """A high-level risk factor theme summarized by the LLM with citations."""

    theme_title: str = Field(description="Neutral theme title")
    summary: str = Field(
        description="One or two sentence plain-language summary of the risk theme"
    )
    supporting_headings: list[str] = Field(
        default_factory=list,
        description="Specific risk factor headings cited from the prospectus",
    )
    page_references: list[int] = Field(
        default_factory=list,
        description="Source page numbers where headings and text appear",
    )


class LLMRiskReviewOutput(BaseModel):
    """Structured LLM synthesis of qualitative risk themes and use of proceeds."""

    document_id: str
    model_name: str
    themes: list[RiskThemeItem] = Field(default_factory=list)
    dropped_themes_verification_failed: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Themes removed due to invalid or unverified citations",
    )
    citation_warnings: list[str] = Field(default_factory=list)
