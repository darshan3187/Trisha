"""Semantic schema validation for LLM extraction outputs across primary and fallback models."""

from typing import Any

from pydantic import BaseModel

from ipo_pipeline.extraction.schema import Sourced

VALID_STATUSES = {"found", "not_found", "ambiguous"}

VALID_UNITS = {
    "crore",
    "crores",
    "inr crore",
    "inr crores",
    "rs crore",
    "rs crores",
    "₹ crore",
    "₹ crores",
    "lakh",
    "lakhs",
    "inr lakh",
    "inr lakhs",
    "rs lakh",
    "rs lakhs",
    "₹ lakh",
    "₹ lakhs",
    "million",
    "millions",
    "billion",
    "billions",
    "inr",
    "rs",
    "₹",
    "rupees",
    "inr million",
    "%",
    "percent",
    "percentage",
    "shares",
    "equity shares",
    "lots",
    "per share",
    "inr per share",
    "rs per share",
    "times",
    "x",
    "ratio",
}

NUMERIC_FIELD_SUBSTRINGS = [
    "revenue",
    "profit",
    "ebitda",
    "net_worth",
    "borrowings",
    "assets",
    "cash_flow",
    "eps",
    "nav",
    "ronw",
    "amount",
    "size",
    "face_value",
    "lot_size",
    "pe_ratio",
    "pb_ratio",
    "roe",
    "percentage",
    "holding",
    "case_count",
]


def validate_extracted_group(content: BaseModel, group_name: str) -> list[str]:
    """Validate extracted group data for structural, financial, and semantic consistency.

    Checks:
    - Required fields (e.g., non-empty 'period' for financial statements).
    - Financial year period formatting.
    - Recognized currency and unit markers.
    - Numeric values validity and parseability.
    - Source page reference bounds (page >= 1).
    - Missing values consistency (value is None must have status 'not_found' or 'ambiguous').
    - Extraction status valid enum ('found', 'not_found', or 'ambiguous').

    Returns a list of validation error descriptions. Empty list indicates valid output.
    """
    errors: list[str] = []

    # 1. Financials group specific validations
    if group_name == "financials":
        years = getattr(content, "years", [])
        if not isinstance(years, list):
            errors.append(
                "FinancialsSummary.years must be a list of fiscal year objects."
            )
        else:
            for i, yr in enumerate(years):
                period = getattr(yr, "period", "")
                if not period or not isinstance(period, str) or not period.strip():
                    errors.append(
                        f"FinancialsSummary.years[{i}]: 'period' is a required field."
                    )
                else:
                    p_clean = period.strip().lower()
                    # Accept common fiscal year designations: FY2024, FY24, FY 2024, 2024, Stub, Period ended...
                    is_valid_period = (
                        p_clean.startswith("fy")
                        or p_clean.startswith("stub")
                        or p_clean.startswith("period")
                        or p_clean.startswith("six")
                        or p_clean.startswith("three")
                        or p_clean.startswith("nine")
                        or any(
                            yr_marker in p_clean for yr_marker in ["202", "201", "200"]
                        )
                    )
                    if not is_valid_period:
                        errors.append(
                            f"FinancialsSummary.years[{i}]: period '{period}' does not match recognized fiscal year patterns."
                        )

    # 2. General traversal of all Sourced nodes and nested models
    def _traverse(node: Any, path: str) -> None:
        if isinstance(node, Sourced):
            # A. Extraction status enum
            if node.status not in VALID_STATUSES:
                errors.append(
                    f"{path}: status '{node.status}' is invalid (must be 'found', 'not_found', or 'ambiguous')."
                )

            # B. Missing value consistency
            if node.value is None and node.status == "found":
                errors.append(
                    f"{path}: status cannot be 'found' when value is null/missing."
                )

            # C. Source page references
            if node.page is not None and (
                not isinstance(node.page, int) or node.page < 1
            ):
                errors.append(
                    f"{path}: page reference '{node.page}' must be a positive 1-based integer (>= 1)."
                )

            # D. Currency and units validation
            if (
                node.unit is not None
                and isinstance(node.unit, str)
                and node.unit.strip()
            ):
                clean_unit = node.unit.strip().lower()
                is_recognized = clean_unit in VALID_UNITS or any(
                    u in clean_unit
                    for u in [
                        "crore",
                        "lakh",
                        "inr",
                        "rs",
                        "₹",
                        "%",
                        "share",
                        "million",
                        "billion",
                    ]
                )
                if not is_recognized:
                    errors.append(f"{path}: unrecognized unit '{node.unit}'.")

            # E. Numeric values validity
            if node.value is not None:
                leaf_name = path.split(".")[-1].split("[")[0].lower()
                is_numeric_field = any(
                    sub in leaf_name for sub in NUMERIC_FIELD_SUBSTRINGS
                )
                if is_numeric_field:
                    val = node.value
                    if isinstance(val, int | float):
                        pass  # valid numeric type
                    elif isinstance(val, str):
                        cleaned = val.replace(",", "").replace("%", "").strip()
                        # Allow unstated placeholders in DRHP (e.g. price band '[●]')
                        if cleaned not in ("[●]", "[*]", "●", "*", "n/a", "null", ""):
                            try:
                                float(cleaned)
                            except ValueError:
                                errors.append(
                                    f"{path}: numeric value '{node.value}' cannot be converted to a valid number."
                                )

        elif isinstance(node, BaseModel):
            for field_name, field_val in node:
                _traverse(field_val, f"{path}.{field_name}" if path else field_name)
        elif isinstance(node, list):
            for i, item in enumerate(node):
                _traverse(item, f"{path}[{i}]")

    _traverse(content, group_name)
    return errors
