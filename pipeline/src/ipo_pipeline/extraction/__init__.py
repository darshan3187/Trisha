"""Structured extraction module for IPO Analyzer.

Defines the Pydantic schema for extracted offer document data and wraps LLM extraction.
"""

from ipo_pipeline.extraction.schema import (
    SCHEMA_VERSION,
    CompanyBasics,
    ExtractionOutput,
    FinancialsSummary,
    FiscalYearFinancials,
    IssueDetails,
    LitigationItem,
    LitigationSummary,
    ObjectOfIssueItem,
    ObjectsOfIssue,
    PeerComparisonItem,
    PeersSummary,
    PromotersAndShareholders,
    RiskFactorItem,
    RiskFactorsSummary,
    Sourced,
)

__all__ = [
    "SCHEMA_VERSION",
    "CompanyBasics",
    "ExtractionOutput",
    "FinancialsSummary",
    "FiscalYearFinancials",
    "IssueDetails",
    "LitigationItem",
    "LitigationSummary",
    "ObjectOfIssueItem",
    "ObjectsOfIssue",
    "PeerComparisonItem",
    "PeersSummary",
    "PromotersAndShareholders",
    "RiskFactorItem",
    "RiskFactorsSummary",
    "Sourced",
]
