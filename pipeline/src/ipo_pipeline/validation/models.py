"""Data models for deterministic financial validation checks and confidence reporting."""

from typing import Literal

from pydantic import BaseModel, Field

ValidationSeverity = Literal["error", "warning", "info"]


class ValidationIssue(BaseModel):
    """Specific finding from a validation check."""

    id: str = Field(..., description="Check identifier (e.g. 'V-01', 'V-02')")
    severity: ValidationSeverity = Field(
        ..., description="'error', 'warning', or 'info'"
    )
    message: str = Field(..., description="Clear plain-language explanation of finding")
    affected_fields: list[str] = Field(
        default_factory=list, description="Schema field paths involved"
    )
    pages: list[int] = Field(
        default_factory=list, description="Source pages cited for affected fields"
    )


class ConfidenceSummary(BaseModel):
    """Aggregate counts of validation findings for user interface confidence indicators."""

    error_count: int = Field(default=0)
    warning_count: int = Field(default=0)
    info_count: int = Field(default=0)


class ValidationOutput(BaseModel):
    """Root artifact produced by the validation stage."""

    document_id: str = Field(..., description="SHA-256 hash of the offer document")
    schema_version: str = Field(default="1.0.0")
    is_valid: bool = Field(
        default=True,
        description="True if zero errors were detected (warnings and info are allowed)",
    )
    issues: list[ValidationIssue] = Field(default_factory=list)
    confidence_summary: ConfidenceSummary = Field(default_factory=ConfidenceSummary)
