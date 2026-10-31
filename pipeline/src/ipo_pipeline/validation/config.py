"""Configurable thresholds for deterministic validation checks.

ALL DEFAULTS ARE PROVISIONAL AND MUST BE REVIEWED BY A HUMAN ANALYST.
NO DEFAULT IS AN INDUSTRY STANDARD.
"""

from decimal import Decimal

from pydantic import BaseModel, Field


class ValidationConfig(BaseModel):
    """Runtime configuration for validation tolerances and warning thresholds."""

    # V-02: Balance check relative tolerance
    # Provisional: 2.0% allowed rounding variance between assets and (liabilities + net worth)
    balance_check_relative_tolerance: Decimal = Field(
        default=Decimal("0.02"),
        description="PROVISIONAL / NEEDS HUMAN DECISION: Relative tolerance for balance sheet equality.",
    )

    # V-05: Issue size reconciliation relative tolerance
    # Provisional: 1.0% allowed variance between (Fresh + OFS) and Total Issue Size
    issue_size_relative_tolerance: Decimal = Field(
        default=Decimal("0.01"),
        description="PROVISIONAL / NEEDS HUMAN DECISION: Relative tolerance for fresh + OFS = total issue size.",
    )

    # V-06: Objects of issue reconciliation relative tolerance
    # Provisional: 5.0% variance between objects sum and fresh issue proceeds
    objects_sum_relative_tolerance: Decimal = Field(
        default=Decimal("0.05"),
        description="PROVISIONAL / NEEDS HUMAN DECISION: Relative tolerance for objects sum vs fresh proceeds.",
    )

    # V-07: Valid percentage range
    min_percentage: Decimal = Field(
        default=Decimal("0.0"),
        description="PROVISIONAL: Minimum valid percentage (0.0%).",
    )
    max_percentage: Decimal = Field(
        default=Decimal("100.0"),
        description="PROVISIONAL: Maximum valid percentage (100.0%).",
    )

    # V-10: Year-over-Year jump threshold for revenue and profit
    # Provisional: 200% change (3x growth or severe decline) triggers an informational flag
    yoy_jump_warning_threshold: Decimal = Field(
        default=Decimal("2.0"),
        description="PROVISIONAL / NEEDS HUMAN DECISION: Relative jump (200% / 3x) flagging large YoY changes.",
    )
