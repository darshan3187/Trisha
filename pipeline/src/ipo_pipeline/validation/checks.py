"""Implementation of deterministic validation checks V-01 through V-10."""

import re
from decimal import Decimal
from typing import Any

from pydantic import BaseModel

from ipo_pipeline.extraction.schema import ExtractionOutput, Sourced
from ipo_pipeline.units import (
    UnitConversionError,
    detect_mixed_units,
    normalize_to_canonical,
    parse_to_decimal,
)
from ipo_pipeline.validation.config import ValidationConfig
from ipo_pipeline.validation.models import ValidationIssue


def _extract_pages(*sourced_nodes: Any) -> list[int]:
    """Helper to gather non-null pages from Sourced fields."""
    pages: set[int] = set()
    for node in sourced_nodes:
        if isinstance(node, Sourced) and node.page is not None:
            pages.add(node.page)
    return sorted(pages)


def check_v01_required_fields(
    extraction: ExtractionOutput, issues: list[ValidationIssue]
) -> None:
    """V-01: Check that required core fields are present in the extraction."""
    missing: list[str] = []

    # 1. Company name
    if (
        not extraction.company_basics.name.value
        or extraction.company_basics.name.status != "found"
    ):
        missing.append("company_basics.name")

    # 2. Total issue size or shares
    if (
        not extraction.issue_details.total_issue_size.value
        or extraction.issue_details.total_issue_size.status != "found"
    ) and (
        not extraction.issue_details.fresh_issue_amount.value
        or extraction.issue_details.fresh_issue_amount.status != "found"
    ):
        missing.append("issue_details.total_issue_size")

    # 3. Face value
    if (
        extraction.issue_details.face_value.value is None
        or extraction.issue_details.face_value.status != "found"
    ):
        missing.append("issue_details.face_value")

    # 4. Promoter names
    if (
        not extraction.promoters_and_shareholders.promoter_names.value
        or extraction.promoters_and_shareholders.promoter_names.status != "found"
    ):
        missing.append("promoters_and_shareholders.promoter_names")

    # 5. Financial history: at least 1 fiscal period with revenue, PAT, and net worth
    has_valid_year = False
    if extraction.financials and extraction.financials.years:
        for y in extraction.financials.years:
            rev_ok = (
                y.revenue_from_operations.value is not None
                and y.revenue_from_operations.status == "found"
            )
            pat_ok = (
                y.profit_after_tax.value is not None
                and y.profit_after_tax.status == "found"
            )
            nw_ok = y.net_worth.value is not None and y.net_worth.status == "found"
            if rev_ok or pat_ok or nw_ok:
                has_valid_year = True
                break

    if not has_valid_year:
        missing.append("financials.years (at least one populated fiscal period)")

    if missing:
        issues.append(
            ValidationIssue(
                id="V-01",
                severity="error",
                message=f"Missing required prospectus fields: {', '.join(missing)}.",
                affected_fields=missing,
                pages=[],
            )
        )


def check_v02_balance_check(
    extraction: ExtractionOutput,
    config: ValidationConfig,
    issues: list[ValidationIssue],
) -> None:
    """V-02: Check that Total Assets equal or exceed Net Worth + Borrowings within tolerance."""
    if not extraction.financials or not extraction.financials.years:
        return

    for y in extraction.financials.years:
        if (
            y.total_assets.value is not None
            and y.net_worth.value is not None
            and y.total_borrowings.value is not None
        ):
            try:
                norm_assets = normalize_to_canonical(
                    y.total_assets.value, y.total_assets.unit
                )
                norm_nw = normalize_to_canonical(y.net_worth.value, y.net_worth.unit)
                norm_debt = normalize_to_canonical(
                    y.total_borrowings.value, y.total_borrowings.unit
                )

                if norm_assets and norm_nw and norm_debt:
                    assets_val = norm_assets.canonical_value
                    capital_val = norm_nw.canonical_value + norm_debt.canonical_value

                    # In corporate balance sheets, Assets = Equity + Liabilities.
                    # Total Borrowings is a subset of Total Liabilities, so Net Worth + Borrowings <= Total Assets.
                    if capital_val > assets_val:
                        diff = capital_val - assets_val
                        rel_diff = (
                            diff / assets_val if assets_val > 0 else Decimal("1.0")
                        )
                        if rel_diff > config.balance_check_relative_tolerance:
                            pages = _extract_pages(
                                y.total_assets, y.net_worth, y.total_borrowings
                            )
                            issues.append(
                                ValidationIssue(
                                    id="V-02",
                                    severity="warning",
                                    message=(
                                        f"Balance check anomaly in {y.period}: Net Worth + Total Borrowings "
                                        f"({capital_val:,.0f} INR) exceeds Total Assets ({assets_val:,.0f} INR) "
                                        f"by {diff:,.0f} INR ({rel_diff * 100:.1f}%), exceeding "
                                        f"tolerance of {config.balance_check_relative_tolerance * 100:.1f}%."
                                    ),
                                    affected_fields=[
                                        f"financials.{y.period}.total_assets",
                                        f"financials.{y.period}.net_worth",
                                        f"financials.{y.period}.total_borrowings",
                                    ],
                                    pages=pages,
                                )
                            )
            except UnitConversionError as ue:
                issues.append(
                    ValidationIssue(
                        id="V-02",
                        severity="warning",
                        message=f"Balance check skipped for {y.period} due to unit conversion error: {ue}",
                        affected_fields=[f"financials.{y.period}"],
                        pages=_extract_pages(
                            y.total_assets, y.net_worth, y.total_borrowings
                        ),
                    )
                )


def check_v03_consistent_units(
    extraction: ExtractionOutput, issues: list[ValidationIssue]
) -> None:
    """V-03: Ensure units are consistent across financial statements for the same fiscal year."""
    if not extraction.financials or not extraction.financials.years:
        return

    for y in extraction.financials.years:
        units_in_year: list[str] = []
        for field_name in [
            "revenue_from_operations",
            "total_income",
            "profit_after_tax",
            "ebitda",
            "net_worth",
            "total_borrowings",
            "total_assets",
            "cash_flow_from_operations",
        ]:
            field_node = getattr(y, field_name, None)
            if (
                field_node
                and field_node.unit
                and field_node.status == "found"
                and field_node.value is not None
            ):
                units_in_year.append(str(field_node.unit))

        mixed = detect_mixed_units(units_in_year)
        if mixed:
            pages = _extract_pages(
                y.revenue_from_operations, y.profit_after_tax, y.net_worth
            )
            issues.append(
                ValidationIssue(
                    id="V-03",
                    severity="warning",
                    message=(
                        f"Mixed financial currency units detected in {y.period}: {mixed}. "
                        "Values may require explicit normalization."
                    ),
                    affected_fields=[f"financials.{y.period}"],
                    pages=pages,
                )
            )


def check_v04_chronological_years(
    extraction: ExtractionOutput, issues: list[ValidationIssue]
) -> None:
    """V-04: Ensure fiscal reporting periods are distinct and ordered plausibly."""
    if not extraction.financials or not extraction.financials.years:
        return

    seen_periods: set[str] = set()
    years_extracted: list[int] = []

    for y in extraction.financials.years:
        p = y.period.strip()
        if p in seen_periods:
            issues.append(
                ValidationIssue(
                    id="V-04",
                    severity="error",
                    message=f"Duplicate fiscal period detected: '{p}'. Each reporting period must be distinct.",
                    affected_fields=["financials.years"],
                    pages=[],
                )
            )
        seen_periods.add(p)

        # Extract 4-digit year if present (e.g. FY2026, 2024)
        m = re.search(r"20\d\d", p)
        if m:
            years_extracted.append(int(m.group(0)))

    # Check order: typically descending (e.g. 2026, 2025, 2024) or ascending (2024, 2025, 2026)
    if len(years_extracted) >= 2:
        is_descending = all(
            years_extracted[i] >= years_extracted[i + 1]
            for i in range(len(years_extracted) - 1)
        )
        is_ascending = all(
            years_extracted[i] <= years_extracted[i + 1]
            for i in range(len(years_extracted) - 1)
        )
        if not (is_descending or is_ascending):
            issues.append(
                ValidationIssue(
                    id="V-04",
                    severity="warning",
                    message=(
                        f"Non-chronological fiscal period order detected: {years_extracted}. "
                        "Expected monotonic order (descending or ascending)."
                    ),
                    affected_fields=["financials.years"],
                    pages=[],
                )
            )


def check_v05_issue_size_sum(
    extraction: ExtractionOutput,
    config: ValidationConfig,
    issues: list[ValidationIssue],
) -> None:
    """V-05: Verify Fresh Issue + Offer for Sale equals Total Issue Size within tolerance."""
    iss = extraction.issue_details
    if (
        iss.fresh_issue_amount.value is not None
        and iss.offer_for_sale_amount.value is not None
        and iss.total_issue_size.value is not None
    ):
        try:
            # Handle OFS "Nil" / "Not applicable"
            ofs_str = str(iss.offer_for_sale_amount.value).strip().lower()
            if ofs_str in ("nil", "not applicable", "none", "0"):
                norm_ofs_val = Decimal("0")
            else:
                norm_ofs = normalize_to_canonical(
                    iss.offer_for_sale_amount.value, iss.offer_for_sale_amount.unit
                )
                norm_ofs_val = norm_ofs.canonical_value if norm_ofs else Decimal("0")

            norm_fresh = normalize_to_canonical(
                iss.fresh_issue_amount.value, iss.fresh_issue_amount.unit
            )
            norm_total = normalize_to_canonical(
                iss.total_issue_size.value, iss.total_issue_size.unit
            )

            if norm_fresh and norm_total:
                calc_total = norm_fresh.canonical_value + norm_ofs_val
                target_total = norm_total.canonical_value

                diff = abs(calc_total - target_total)
                rel_diff = diff / target_total if target_total > 0 else Decimal("1.0")

                if rel_diff > config.issue_size_relative_tolerance:
                    pages = _extract_pages(
                        iss.fresh_issue_amount,
                        iss.offer_for_sale_amount,
                        iss.total_issue_size,
                    )
                    issues.append(
                        ValidationIssue(
                            id="V-05",
                            severity="warning",
                            message=(
                                f"Issue size reconciliation variance: Fresh Issue ({norm_fresh.canonical_value:,.0f}) + "
                                f"OFS ({norm_ofs_val:,.0f}) = {calc_total:,.0f}, which differs from stated "
                                f"Total Issue Size ({target_total:,.0f}) by {diff:,.0f} "
                                f"({rel_diff * 100:.1f}%), exceeding tolerance of {config.issue_size_relative_tolerance * 100:.1f}%."
                            ),
                            affected_fields=[
                                "issue_details.fresh_issue_amount",
                                "issue_details.offer_for_sale_amount",
                                "issue_details.total_issue_size",
                            ],
                            pages=pages,
                        )
                    )
        except (UnitConversionError, ValueError):
            pass


def check_v06_objects_of_issue_sum(
    extraction: ExtractionOutput,
    config: ValidationConfig,
    issues: list[ValidationIssue],
) -> None:
    """V-06: Check whether Objects of the Issue amounts reconcile to Fresh Issue proceeds."""
    obj = extraction.objects_of_issue
    if not obj or not obj.items:
        return

    items_sum = Decimal("0")
    units: set[str] = set()

    for item in obj.items:
        if item.amount.value is not None and item.amount.status == "found":
            try:
                norm = normalize_to_canonical(item.amount.value, item.amount.unit)
                if norm:
                    items_sum += norm.canonical_value
                    units.add(norm.canonical_unit.value)
            except (UnitConversionError, ValueError):
                continue

    # Add GCP if present
    if (
        obj.general_corporate_purposes_amount.value is not None
        and obj.general_corporate_purposes_amount.status == "found"
    ):
        try:
            norm_gcp = normalize_to_canonical(
                obj.general_corporate_purposes_amount.value,
                obj.general_corporate_purposes_amount.unit,
            )
            if norm_gcp:
                items_sum += norm_gcp.canonical_value
        except (UnitConversionError, ValueError):
            pass

    # Compare with fresh issue amount if available
    fresh_val = extraction.issue_details.fresh_issue_amount
    if (
        fresh_val.value is not None
        and fresh_val.status == "found"
        and items_sum > Decimal("0")
    ):
        try:
            norm_fresh = normalize_to_canonical(fresh_val.value, fresh_val.unit)
            if norm_fresh and norm_fresh.category == "currency":
                diff = abs(items_sum - norm_fresh.canonical_value)
                rel_diff = (
                    diff / norm_fresh.canonical_value
                    if norm_fresh.canonical_value > 0
                    else Decimal("1.0")
                )
                if rel_diff > config.objects_sum_relative_tolerance:
                    issues.append(
                        ValidationIssue(
                            id="V-06",
                            severity="info",
                            message=(
                                f"Objects of the Issue sum ({items_sum:,.0f} INR) differs from stated "
                                f"Fresh Issue amount ({norm_fresh.canonical_value:,.0f} INR) by {diff:,.0f} INR "
                                f"({rel_diff * 100:.1f}%). (Fresh proceeds may include issue expenses or offer for sale)."
                            ),
                            affected_fields=[
                                "objects_of_issue.items",
                                "issue_details.fresh_issue_amount",
                            ],
                            pages=_extract_pages(fresh_val),
                        )
                    )
        except (UnitConversionError, ValueError):
            pass


def check_v07_percentage_plausibility(
    extraction: ExtractionOutput,
    config: ValidationConfig,
    issues: list[ValidationIssue],
) -> None:
    """V-07: Ensure percentages are between 0 and 100, and promoter dilution is plausible."""
    pr = extraction.promoters_and_shareholders

    for field_name, node in [
        ("promoter_holding_pre_issue", pr.promoter_holding_pre_issue),
        ("promoter_holding_post_issue", pr.promoter_holding_post_issue),
    ]:
        if node.value is not None and node.status == "found":
            try:
                dec_val = parse_to_decimal(node.value)
                if dec_val < config.min_percentage or dec_val > config.max_percentage:
                    issues.append(
                        ValidationIssue(
                            id="V-07",
                            severity="error",
                            message=(
                                f"Percentage out of valid range [0, 100] for {field_name}: "
                                f"{dec_val}%."
                            ),
                            affected_fields=[
                                f"promoters_and_shareholders.{field_name}"
                            ],
                            pages=_extract_pages(node),
                        )
                    )
            except (ValueError, TypeError):
                continue

    # Plausibility check: Post-issue holding <= Pre-issue holding (dilution)
    if (
        pr.promoter_holding_pre_issue.value is not None
        and pr.promoter_holding_post_issue.value is not None
        and pr.promoter_holding_pre_issue.status == "found"
        and pr.promoter_holding_post_issue.status == "found"
    ):
        try:
            pre_val = parse_to_decimal(pr.promoter_holding_pre_issue.value)
            post_val = parse_to_decimal(pr.promoter_holding_post_issue.value)
            if post_val > pre_val:
                issues.append(
                    ValidationIssue(
                        id="V-07",
                        severity="warning",
                        message=(
                            f"Promoter post-issue holding ({post_val}%) is greater than pre-issue holding "
                            f"({pre_val}%). Typical IPOs involve dilution unless promoters are subscribing to the issue."
                        ),
                        affected_fields=[
                            "promoters_and_shareholders.promoter_holding_pre_issue",
                            "promoters_and_shareholders.promoter_holding_post_issue",
                        ],
                        pages=_extract_pages(
                            pr.promoter_holding_pre_issue,
                            pr.promoter_holding_post_issue,
                        ),
                    )
                )
        except (ValueError, TypeError):
            pass


def check_v08_price_band_rhp(
    extraction: ExtractionOutput, issues: list[ValidationIssue]
) -> None:
    """V-08: Validate price band logic (low <= high; present only if RHP)."""
    pb_node = extraction.issue_details.price_band
    if pb_node.value is not None and pb_node.status == "found":
        val_str = str(pb_node.value).strip()

        # Check for placeholder '[●]' (typical in DRHPs)
        if "[●]" in val_str or "to be determined" in val_str.lower():
            # Stated as placeholder; not a determined numerical price band
            return

        # Check for numeric range (e.g., "Rs. 100 to Rs. 105", "100 - 105")
        numbers = re.findall(r"\d+(?:\.\d+)?", val_str.replace(",", ""))
        if len(numbers) >= 2:
            try:
                low = Decimal(numbers[0])
                high = Decimal(numbers[1])
                if low > high:
                    issues.append(
                        ValidationIssue(
                            id="V-08",
                            severity="error",
                            message=f"Price band floor ({low}) is greater than price band cap ({high}).",
                            affected_fields=["issue_details.price_band"],
                            pages=_extract_pages(pb_node),
                        )
                    )
            except Exception:
                pass


def check_v09_citation_ambiguity_carried_forward(
    extraction: ExtractionOutput, issues: list[ValidationIssue]
) -> None:
    """V-09: Propagate citation ambiguity flags from Prompt 03 verification as validation warnings."""

    def _traverse(node: Any, path: str) -> None:
        if isinstance(node, Sourced):
            if node.status == "ambiguous":
                issues.append(
                    ValidationIssue(
                        id="V-09",
                        severity="warning",
                        message=(
                            f"Field '{path}' was flagged as ambiguous during citation verification: "
                            f"value '{node.value}' was not deterministically confirmed on cited page {node.page}."
                        ),
                        affected_fields=[path],
                        pages=[node.page] if node.page is not None else [],
                    )
                )
        elif isinstance(node, BaseModel):
            for field_name, val in node:
                _traverse(val, f"{path}.{field_name}" if path else field_name)
        elif isinstance(node, list):
            for i, item in enumerate(node):
                _traverse(item, f"{path}[{i}]")

    _traverse(extraction, "")


def check_v10_yoy_jumps(
    extraction: ExtractionOutput,
    config: ValidationConfig,
    issues: list[ValidationIssue],
) -> None:
    """V-10: Flag extremely large year-over-year jumps (>200% / 3x growth) for human review."""
    if not extraction.financials or len(extraction.financials.years) < 2:
        return

    years = extraction.financials.years

    for i in range(len(years) - 1):
        curr_yr = years[i]
        prev_yr = years[i + 1]

        for metric_name in ["revenue_from_operations", "profit_after_tax"]:
            curr_node = getattr(curr_yr, metric_name)
            prev_node = getattr(prev_yr, metric_name)

            if (
                curr_node.value is not None
                and prev_node.value is not None
                and curr_node.status == "found"
                and prev_node.status == "found"
            ):
                try:
                    c_norm = normalize_to_canonical(curr_node.value, curr_node.unit)
                    p_norm = normalize_to_canonical(prev_node.value, prev_node.unit)

                    if c_norm and p_norm and p_norm.canonical_value > Decimal("0"):
                        c_val = c_norm.canonical_value
                        p_val = p_norm.canonical_value

                        growth_ratio = (c_val - p_val) / p_val
                        if abs(growth_ratio) >= config.yoy_jump_warning_threshold:
                            pct_change = growth_ratio * 100
                            issues.append(
                                ValidationIssue(
                                    id="V-10",
                                    severity="info",
                                    message=(
                                        f"Large YoY change flagged in {metric_name.replace('_', ' ')}: "
                                        f"{pct_change:+.1f}% from {prev_yr.period} to {curr_yr.period} "
                                        f"(exceeds {config.yoy_jump_warning_threshold * 100:.0f}% threshold). "
                                        "Requires analyst review for acquisitions or restatements."
                                    ),
                                    affected_fields=[
                                        f"financials.{curr_yr.period}.{metric_name}",
                                        f"financials.{prev_yr.period}.{metric_name}",
                                    ],
                                    pages=_extract_pages(curr_node, prev_node),
                                )
                            )
                except (UnitConversionError, ValueError):
                    continue
