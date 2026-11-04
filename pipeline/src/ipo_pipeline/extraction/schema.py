"""Pydantic extraction schema for structured IPO offer document data."""

from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field

SCHEMA_VERSION: str = "1.0.0"

T = TypeVar("T")


class Sourced(BaseModel, Generic[T]):
    """Wrapper encapsulating an extracted value alongside source citation and status metadata."""

    value: T | None = Field(
        default=None,
        description="Extracted raw value exactly as stated in the document",
    )
    unit: str | None = Field(
        default=None,
        description="Unit as printed (e.g., 'INR Crore', 'INR Lakh', '%', 'shares')",
    )
    page: int | None = Field(
        default=None,
        description="1-based physical PDF page index where the value was found",
    )
    page_label: str | None = Field(
        default=None,
        description="Printed or logical page label from document margin if present",
    )
    section: str | None = Field(
        default=None,
        description="Canonical section identifier where the value was found",
    )
    status: Literal["found", "not_found", "ambiguous"] = Field(
        default="not_found",
        description="Extraction status: 'found', 'not_found', or 'ambiguous'",
    )
    note: str | None = Field(
        default=None,
        description="Optional context or footnote note",
    )


class CompanyBasics(BaseModel):
    """Company identification and overview."""

    name: Sourced[str] = Field(default_factory=Sourced)
    business_summary: Sourced[str] = Field(default_factory=Sourced)
    sector: Sourced[str] = Field(default_factory=Sourced)


class IssueDetails(BaseModel):
    """Issue offering structure, price band, and reservations."""

    issue_type: Sourced[str] = Field(
        default_factory=Sourced,
        description="'Book Built' or 'Fixed Price'",
    )
    total_issue_size: Sourced[float | str] = Field(default_factory=Sourced)
    fresh_issue_amount: Sourced[float | str] = Field(default_factory=Sourced)
    offer_for_sale_amount: Sourced[float | str] = Field(default_factory=Sourced)
    face_value: Sourced[float | str] = Field(default_factory=Sourced)
    price_band: Sourced[str] = Field(
        default_factory=Sourced,
        description="RHP only; null for DRHP",
    )
    lot_size: Sourced[int | str] = Field(
        default_factory=Sourced,
        description="RHP only; minimum bid lot size",
    )
    listing_exchanges: Sourced[str] = Field(default_factory=Sourced)
    lock_in_details: Sourced[str] = Field(default_factory=Sourced)
    reservation_categories: Sourced[str] = Field(default_factory=Sourced)


class PromotersAndShareholders(BaseModel):
    """Promoter holdings and principal shareholder details."""

    promoter_names: Sourced[str] = Field(default_factory=Sourced)
    promoter_holding_pre_issue: Sourced[float | str] = Field(default_factory=Sourced)
    promoter_holding_post_issue: Sourced[float | str] = Field(default_factory=Sourced)
    significant_shareholders: Sourced[str] = Field(default_factory=Sourced)
    promoter_pledge_details: Sourced[str] = Field(default_factory=Sourced)


class FiscalYearFinancials(BaseModel):
    """Financial metrics for a single reporting period (fiscal year or stub)."""

    period: str = Field(..., description="e.g. 'FY2024', 'FY2023', 'FY2022', or 'Stub'")
    revenue_from_operations: Sourced[float | str] = Field(default_factory=Sourced)
    total_income: Sourced[float | str] = Field(default_factory=Sourced)
    profit_after_tax: Sourced[float | str] = Field(default_factory=Sourced)
    ebitda: Sourced[float | str] = Field(default_factory=Sourced)
    net_worth: Sourced[float | str] = Field(default_factory=Sourced)
    total_borrowings: Sourced[float | str] = Field(default_factory=Sourced)
    total_assets: Sourced[float | str] = Field(default_factory=Sourced)
    cash_flow_from_operations: Sourced[float | str] = Field(default_factory=Sourced)
    basic_eps: Sourced[float | str] = Field(default_factory=Sourced)
    diluted_eps: Sourced[float | str] = Field(default_factory=Sourced)
    nav_per_share: Sourced[float | str] = Field(default_factory=Sourced)
    ronw: Sourced[float | str] = Field(default_factory=Sourced)


class FinancialsSummary(BaseModel):
    """Multi-year financial history."""

    years: list[FiscalYearFinancials] = Field(default_factory=list)


class ObjectOfIssueItem(BaseModel):
    """Specific line item for utilization of issue proceeds."""

    description: Sourced[str] = Field(default_factory=Sourced)
    amount: Sourced[float | str] = Field(default_factory=Sourced)
    percentage: Sourced[float | str] = Field(default_factory=Sourced)


class ObjectsOfIssue(BaseModel):
    """Objects of the offer and fund deployment schedule."""

    general_corporate_purposes_amount: Sourced[float | str] = Field(
        default_factory=Sourced
    )
    items: list[ObjectOfIssueItem] = Field(default_factory=list)


class RiskFactorItem(BaseModel):
    """Risk factor heading with page reference."""

    title: Sourced[str] = Field(default_factory=Sourced)
    page: int | None = Field(default=None)


class RiskFactorsSummary(BaseModel):
    """List of reported risk factors."""

    top_risk_factors: list[RiskFactorItem] = Field(default_factory=list)


class LitigationItem(BaseModel):
    """Material litigation summary category."""

    category: Sourced[str] = Field(default_factory=Sourced)
    case_count: Sourced[int | str] = Field(default_factory=Sourced)
    aggregate_amount: Sourced[float | str] = Field(default_factory=Sourced)


class LitigationSummary(BaseModel):
    """Outstanding litigation against company, promoters, or directors."""

    total_amount: Sourced[float | str] = Field(default_factory=Sourced)
    items: list[LitigationItem] = Field(default_factory=list)


class RelatedPartyTransactionsSummary(BaseModel):
    """Aggregate volume of related party transactions."""

    total_amount: Sourced[float | str] = Field(default_factory=Sourced)
    description: Sourced[str] = Field(default_factory=Sourced)


class PeerComparisonItem(BaseModel):
    """Peer company financial and valuation benchmark from Basis for Issue Price."""

    peer_name: Sourced[str] = Field(default_factory=Sourced)
    pe_ratio: Sourced[float | str] = Field(default_factory=Sourced)
    pb_ratio: Sourced[float | str] = Field(default_factory=Sourced)
    roe_percent: Sourced[float | str] = Field(default_factory=Sourced)
    revenue: Sourced[float | str] = Field(default_factory=Sourced)


class PeersSummary(BaseModel):
    """Listed peer comparisons."""

    peer_list: list[PeerComparisonItem] = Field(default_factory=list)


class ExtractionOutput(BaseModel):
    """Complete root structured output of the LLM extraction stage."""

    document_id: str = Field(..., description="SHA-256 hash of the source PDF")
    schema_version: str = Field(default=SCHEMA_VERSION)
    document_type: str = Field(
        default="DRHP", description="Document type: 'RHP' or 'DRHP'"
    )
    company_basics: CompanyBasics = Field(default_factory=CompanyBasics)
    issue_details: IssueDetails = Field(default_factory=IssueDetails)
    promoters_and_shareholders: PromotersAndShareholders = Field(
        default_factory=PromotersAndShareholders
    )
    financials: FinancialsSummary = Field(default_factory=FinancialsSummary)
    objects_of_issue: ObjectsOfIssue = Field(default_factory=ObjectsOfIssue)
    risk_factors: RiskFactorsSummary = Field(default_factory=RiskFactorsSummary)
    litigation: LitigationSummary = Field(default_factory=LitigationSummary)
    related_party_transactions: RelatedPartyTransactionsSummary = Field(
        default_factory=RelatedPartyTransactionsSummary
    )
    peers: PeersSummary = Field(default_factory=PeersSummary)

    group_status: dict[str, str] = Field(
        default_factory=dict,
        description="Per-group extraction status: 'success', 'failed', 'cached', 'skipped', or 'review_required'",
    )
    group_models: dict[str, str] = Field(
        default_factory=dict,
        description="Records which model processed each extraction group (e.g., 'gemini-3.6-flash' or 'gemini-3.5-flash')",
    )
    review_required: dict[str, bool] = Field(
        default_factory=dict,
        description="Flags groups that require human review if fallback output failed validation",
    )
    verification_warnings: list[str] = Field(
        default_factory=list,
        description="Warnings from deterministic citation verification",
    )
