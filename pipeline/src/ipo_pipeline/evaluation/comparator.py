"""Evaluation comparator comparing extracted Pydantic models against human answer keys."""

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from ipo_pipeline.extraction.schema import ExtractionOutput


class ComparisonResult(BaseModel):
    """Field-level comparison outcome between answer key and extraction."""

    field_path: str
    expected_value: Any = None
    actual_value: Any = None
    value_match: bool = False
    page_expected: int | None = None
    page_actual: int | None = None
    page_match: bool = False
    is_free_text: bool = False
    note: str = ""


class DocumentEvalReport(BaseModel):
    """Evaluation summary for a single document."""

    document_id: str
    document_name: str
    total_evaluable_fields: int = 0
    matched_fields: int = 0
    mismatched_fields: int = 0
    accuracy_percent: float = 0.0
    page_citations_evaluated: int = 0
    page_citations_matched: int = 0
    citation_accuracy_percent: float = 0.0
    field_results: list[ComparisonResult] = Field(default_factory=list)
    verification_warnings: list[str] = Field(default_factory=list)


class EvaluationReport(BaseModel):
    """Aggregate evaluation report across all evaluated answer keys."""

    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    total_documents: int = 0
    total_evaluable_fields: int = 0
    total_matched_fields: int = 0
    overall_accuracy_percent: float = 0.0
    document_reports: list[DocumentEvalReport] = Field(default_factory=list)


def normalize_numeric(val: Any) -> float | None:
    """Safely convert strings or numbers to floats for comparison."""
    if val is None:
        return None
    if isinstance(val, int | float):
        return float(val)
    if isinstance(val, str):
        cleaned = val.replace(",", "").replace("%", "").strip()
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def compare_values(
    expected: Any,
    actual: Any,
    tolerance: float = 0.0,
    expected_unit: str | None = None,
    actual_unit: str | None = None,
) -> bool:
    """Compare two values with optional numeric tolerance, unit normalization, and string substring matching."""
    if expected is None and actual is None:
        return True
    if expected is None or actual is None:
        return False

    # Try numeric comparison
    num_exp = normalize_numeric(expected)
    num_act = normalize_numeric(actual)

    if num_exp is not None and num_act is not None:
        # Check if units require scaling (e.g. Crore vs Million: 1 Crore = 10 Million)
        exp_u = (expected_unit or "").strip().lower()
        act_u = (actual_unit or "").strip().lower()

        if "crore" in exp_u and ("million" in act_u or "mn" in act_u):
            scaled_exp = num_exp * 10.0
            if abs(scaled_exp - num_act) <= max(tolerance, 1.0):
                return True
        elif ("million" in exp_u or "mn" in exp_u) and "crore" in act_u:
            scaled_act = num_act * 10.0
            if abs(num_exp - scaled_act) <= max(tolerance, 1.0):
                return True

        return abs(num_exp - num_act) <= tolerance

    # If expected numeric is found inside actual string (e.g., '270000000' in 'Up to 270,000,000 Equity Shares...')
    if num_exp is not None and isinstance(actual, str):
        act_clean = actual.replace(",", "").replace(" ", "")
        if str(int(num_exp)) in act_clean:
            return True

    # String comparison
    str_exp = str(expected).strip().lower()
    str_act = str(actual).strip().lower()

    if str_exp == str_act:
        return True

    # Nil / Not applicable equivalence
    nil_synonyms = {"nil", "n/a", "na", "not applicable", "none", "zero", "0", "null"}
    if str_exp in nil_synonyms and str_act in nil_synonyms:
        return True

    # Check substring containment (e.g. 'Book Built' in '100% Book Built Issue')
    if str_exp in str_act or str_act in str_exp:
        return True

    # Check comma-separated tokens (e.g. 'BSE, NSE' in 'BSE Limited ... and National Stock Exchange ...')
    if "," in str_exp:
        tokens = [t.strip().lower() for t in str_exp.split(",") if t.strip()]
        if tokens and all(t in str_act for t in tokens):
            return True

    return False


def evaluate_document(
    answer_key_data: dict[str, Any],
    extraction_output: ExtractionOutput,
    numeric_tolerance: float = 0.0,
) -> DocumentEvalReport:
    """Evaluate extraction against answer key dictionary without mutating either."""
    doc_id = str(answer_key_data.get("document_id") or extraction_output.document_id)
    doc_name = str(answer_key_data.get("document_name") or "Unnamed Document")

    results: list[ComparisonResult] = []

    # Helper to traverse answer key
    def _check_sourced_field(
        path: str, key_node: Any, actual_node: Any, is_text: bool = False
    ) -> None:
        if not isinstance(key_node, dict):
            return

        expected_val = key_node.get("value")
        expected_page = key_node.get("page")
        expected_unit = key_node.get("unit")

        # Skip fields where ground truth is null/not populated
        if expected_val is None and expected_page is None:
            return

        actual_val = getattr(actual_node, "value", None) if actual_node else None
        actual_page = getattr(actual_node, "page", None) if actual_node else None
        actual_unit = getattr(actual_node, "unit", None) if actual_node else None

        val_match = compare_values(
            expected_val,
            actual_val,
            tolerance=numeric_tolerance,
            expected_unit=expected_unit,
            actual_unit=actual_unit,
        )

        page_match = False
        if expected_page is not None and actual_page is not None:
            page_match = expected_page == actual_page
        elif expected_page is None and actual_page is None:
            page_match = True

        results.append(
            ComparisonResult(
                field_path=path,
                expected_value=expected_val,
                actual_value=actual_val,
                value_match=val_match,
                page_expected=expected_page,
                page_actual=actual_page,
                page_match=page_match,
                is_free_text=is_text,
                note=str(key_node.get("note") or ""),
            )
        )

    # 1. Company Basics
    cb_key = answer_key_data.get("company_basics", {})
    cb_act = extraction_output.company_basics
    _check_sourced_field(
        "company_basics.name", cb_key.get("name"), getattr(cb_act, "name", None)
    )
    _check_sourced_field(
        "company_basics.business_summary",
        cb_key.get("business_summary"),
        getattr(cb_act, "business_summary", None),
        is_text=True,
    )
    _check_sourced_field(
        "company_basics.sector", cb_key.get("sector"), getattr(cb_act, "sector", None)
    )

    # 2. Issue Details
    iss_key = answer_key_data.get("issue_details", {})
    iss_act = extraction_output.issue_details
    for field in [
        "issue_type",
        "total_issue_size",
        "fresh_issue_amount",
        "offer_for_sale_amount",
        "face_value",
        "price_band",
        "lot_size",
        "listing_exchanges",
    ]:
        _check_sourced_field(
            f"issue_details.{field}", iss_key.get(field), getattr(iss_act, field, None)
        )

    # 3. Promoters
    pr_key = answer_key_data.get("promoters_and_shareholders", {})
    pr_act = extraction_output.promoters_and_shareholders
    _check_sourced_field(
        "promoters.promoter_names",
        pr_key.get("promoter_names"),
        getattr(pr_act, "promoter_names", None),
        is_text=True,
    )
    _check_sourced_field(
        "promoters.holding_pre_issue",
        pr_key.get("promoter_holding_pre_issue"),
        getattr(pr_act, "promoter_holding_pre_issue", None),
    )
    _check_sourced_field(
        "promoters.holding_post_issue",
        pr_key.get("promoter_holding_post_issue"),
        getattr(pr_act, "promoter_holding_post_issue", None),
    )

    # 4. Financials (Fiscal periods)
    fin_key_list = answer_key_data.get("financials", [])
    fin_act_list = (
        extraction_output.financials.years if extraction_output.financials else []
    )
    fin_act_map = {y.period: y for y in fin_act_list}

    if isinstance(fin_key_list, list):
        for item in fin_key_list:
            if not isinstance(item, dict):
                continue
            period = item.get("period", "FY2024")
            act_year = fin_act_map.get(period)
            for f_name in [
                "revenue_from_operations",
                "total_income",
                "profit_after_tax",
                "ebitda",
                "net_worth",
                "total_borrowings",
                "total_assets",
                "cash_flow_from_operations",
                "basic_eps",
                "diluted_eps",
                "nav_per_share",
                "ronw",
            ]:
                _check_sourced_field(
                    f"financials.{period}.{f_name}",
                    item.get(f_name),
                    getattr(act_year, f_name, None) if act_year else None,
                )

    # 5. Objects of Issue
    obj_key = answer_key_data.get("objects_of_issue", {})
    obj_act = extraction_output.objects_of_issue
    _check_sourced_field(
        "objects_of_issue.gcp_amount",
        obj_key.get("general_corporate_purposes_amount"),
        getattr(obj_act, "general_corporate_purposes_amount", None),
    )

    # Calculate metrics
    evaluable = [r for r in results if not r.is_free_text]
    total_eval = len(evaluable)
    matched = sum(1 for r in evaluable if r.value_match)
    mismatched = total_eval - matched
    acc_pct = round((matched / total_eval * 100.0), 2) if total_eval > 0 else 0.0

    citation_eval = [r for r in results if r.page_expected is not None]
    citation_matched = sum(1 for r in citation_eval if r.page_match)
    cit_acc_pct = (
        round((citation_matched / len(citation_eval) * 100.0), 2)
        if citation_eval
        else 0.0
    )

    return DocumentEvalReport(
        document_id=doc_id,
        document_name=doc_name,
        total_evaluable_fields=total_eval,
        matched_fields=matched,
        mismatched_fields=mismatched,
        accuracy_percent=acc_pct,
        page_citations_evaluated=len(citation_eval),
        page_citations_matched=citation_matched,
        citation_accuracy_percent=cit_acc_pct,
        field_results=results,
        verification_warnings=list(extraction_output.verification_warnings),
    )
