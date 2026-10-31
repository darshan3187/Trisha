"""Evaluation harness runner comparing extraction outputs against human answer keys.

Outputs detailed markdown and JSON reports to eval/reports/.
Never modifies answer keys or extraction outputs.
"""

import argparse
import contextlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from ipo_pipeline.evaluation.comparator import (
    DocumentEvalReport,
    EvaluationReport,
    evaluate_document,
)
from ipo_pipeline.extraction.schema import SCHEMA_VERSION, ExtractionOutput


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Run evaluation harness comparing extractions against ground-truth answer keys."
    )
    parser.add_argument(
        "--tolerance",
        type=float,
        default=0.0,
        help="Numeric comparison tolerance (default: 0.0 for exact numeric match).",
    )
    parser.add_argument(
        "--keys-dir",
        type=Path,
        default=Path("eval/answer_keys"),
        help="Directory containing ground truth YAML answer keys.",
    )
    parser.add_argument(
        "--extracted-dir",
        type=Path,
        default=Path("data/extracted"),
        help="Directory containing extracted document JSON outputs.",
    )
    parser.add_argument(
        "--reports-dir",
        type=Path,
        default=Path("eval/reports"),
        help="Directory to write evaluation reports.",
    )
    return parser.parse_args()


def load_answer_keys(keys_dir: Path) -> list[tuple[Path, dict[str, Any]]]:
    """Load all valid YAML answer keys, ignoring templates."""
    if not keys_dir.exists():
        return []

    answer_keys: list[tuple[Path, dict[str, Any]]] = []
    for file_path in sorted(keys_dir.glob("*.y*ml")):
        if file_path.name.lower() in ("template.yaml", "template.yml"):
            continue

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                if isinstance(data, dict):
                    answer_keys.append((file_path, data))
        except (yaml.YAMLError, OSError) as e:
            print(f"[WARNING] Could not parse answer key {file_path}: {e}")

    return answer_keys


def load_extraction(doc_id: str, extracted_dir: Path) -> ExtractionOutput | None:
    """Load existing extraction output from data/extracted/<doc_id>/extraction.json."""
    expected_path = extracted_dir / doc_id / "extraction.json"
    if expected_path.exists():
        try:
            with open(expected_path, "r", encoding="utf-8") as f:
                return ExtractionOutput.model_validate_json(f.read())
        except (ValueError, OSError) as e:
            print(f"[WARNING] Could not parse extraction file {expected_path}: {e}")
    return None


def get_ledger_totals(ledger_path: Path) -> dict[str, Any]:
    """Read usage ledger totals for tokens and estimated cost without reading document text."""
    if not ledger_path.exists():
        return {
            "total_calls": 0,
            "total_input_tokens": 0,
            "total_output_tokens": 0,
            "total_cost_usd": 0.0,
        }

    total_calls = 0
    in_tokens = 0
    out_tokens = 0
    cost = 0.0

    with (
        contextlib.suppress(OSError, json.JSONDecodeError, ValueError),
        open(ledger_path, "r", encoding="utf-8") as f,
    ):
        for line in f:
            line = line.strip()
            if not line:
                continue
            data = json.loads(line)
            total_calls += 1
            in_tokens += int(data.get("input_tokens", 0))
            out_tokens += int(data.get("output_tokens", 0))
            cost += float(data.get("estimated_cost_usd", 0.0))

    return {
        "total_calls": total_calls,
        "total_input_tokens": in_tokens,
        "total_output_tokens": out_tokens,
        "total_cost_usd": round(cost, 6),
    }


def generate_markdown_report(
    report: EvaluationReport, ledger_stats: dict[str, Any], tolerance: float
) -> str:
    """Generate comprehensive markdown summary."""
    lines: list[str] = [
        "# Extraction Evaluation Report",
        "",
        f"- **Timestamp (UTC):** {report.timestamp}",
        f"- **Schema Version:** `{SCHEMA_VERSION}`",
        f"- **Numeric Tolerance:** {tolerance}",
        f"- **Total Documents Evaluated:** {report.total_documents}",
        f"- **Overall Accuracy:** {report.overall_accuracy_percent:.2f}% ({report.total_matched_fields} / {report.total_evaluable_fields} fields)",
        "",
        "## Usage & Cost Summary (from Ledger)",
        f"- **Total LLM Invocations:** {ledger_stats['total_calls']}",
        f"- **Total Input Tokens:** {ledger_stats['total_input_tokens']:,}",
        f"- **Total Output Tokens:** {ledger_stats['total_output_tokens']:,}",
        f"- **Total Estimated Cost:** ${ledger_stats['total_cost_usd']:.4f} USD",
        "",
        "## Document Evaluation Summary",
        "",
        "| Document ID | Document Name | Evaluable Fields | Matched | Mismatched | Value Acc % | Citations Checked | Citation Acc % |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    for d in report.document_reports:
        lines.append(
            f"| `{d.document_id[:12]}...` | {d.document_name} | {d.total_evaluable_fields} | {d.matched_fields} | {d.mismatched_fields} | {d.accuracy_percent:.1f}% | {d.page_citations_evaluated} | {d.citation_accuracy_percent:.1f}% |"
        )

    lines.append("")
    lines.append("## Detailed Field Comparison & Mismatches")

    for d in report.document_reports:
        lines.append(f"\n### Document: {d.document_name} (`{d.document_id[:16]}...`)")
        mismatches = [
            r for r in d.field_results if not r.is_free_text and not r.value_match
        ]
        if not mismatches:
            lines.append("All evaluable fields matched ground truth exactly.")
        else:
            lines.append(
                "| Field Path | Expected Value | Actual Extracted | Page Exp | Page Act | Status |"
            )
            lines.append("| :--- | :--- | :--- | :---: | :---: | :--- |")
            for m in mismatches:
                lines.append(
                    f"| `{m.field_path}` | {m.expected_value} | {m.actual_value} | {m.page_expected} | {m.page_actual} | MISMATCH |"
                )

        if d.verification_warnings:
            lines.append("\n**Citation Verification Warnings:**")
            for w in d.verification_warnings:
                lines.append(f"- {w}")

    lines.append("")
    return "\n".join(lines)


def main() -> int:
    """Main evaluation runner."""
    args = parse_args()

    # Automatically resolve paths if running from a subdirectory (e.g. pipeline/)
    if not args.keys_dir.exists() and (Path("..") / args.keys_dir).exists():
        args.keys_dir = Path("..") / args.keys_dir
    if not args.extracted_dir.exists() and (Path("..") / args.extracted_dir).exists():
        args.extracted_dir = Path("..") / args.extracted_dir
    if not args.reports_dir.exists() and (Path("..") / args.reports_dir).exists():
        args.reports_dir = Path("..") / args.reports_dir

    answer_keys = load_answer_keys(args.keys_dir)
    if not answer_keys:
        print("=================================================================")
        print("EVALUATION HARNESS: NO HUMAN ANSWER KEYS FOUND")
        print("=================================================================")
        print(f"Directory checked: {args.keys_dir.resolve()}")
        print("No answer keys found (excluding TEMPLATE.yaml).")
        print("To evaluate extraction accuracy against ground truth:")
        print("  1. Copy eval/answer_keys/TEMPLATE.yaml to a new YAML file.")
        print("  2. Populate human-verified values and page numbers.")
        print("Accuracy is currently not measured.")
        print("=================================================================")
        return 0

    print(f"Found {len(answer_keys)} answer key(s). Running evaluation...")

    doc_reports: list[DocumentEvalReport] = []
    total_eval = 0
    total_matched = 0

    for file_path, key_data in answer_keys:
        doc_id = str(key_data.get("document_id") or "")
        doc_name = str(key_data.get("document_name") or file_path.stem)

        if not doc_id:
            print(f"[SKIP] Answer key {file_path.name} missing document_id.")
            continue

        extraction = load_extraction(doc_id, args.extracted_dir)
        if not extraction:
            print(
                f"[SKIP] No extraction output found for document '{doc_name}' "
                f"({doc_id}) in {args.extracted_dir / doc_id / 'extraction.json'}."
            )
            continue

        report = evaluate_document(
            answer_key_data=key_data,
            extraction_output=extraction,
            numeric_tolerance=args.tolerance,
        )
        doc_reports.append(report)
        total_eval += report.total_evaluable_fields
        total_matched += report.matched_fields

        print(
            f"  - [{file_path.name}] {doc_name}: "
            f"{report.matched_fields}/{report.total_evaluable_fields} fields matched "
            f"({report.accuracy_percent:.1f}%), "
            f"citation accuracy: {report.citation_accuracy_percent:.1f}%"
        )

    overall_acc = (
        (round(total_matched / total_eval * 100.0, 2)) if total_eval > 0 else 0.0
    )

    eval_report = EvaluationReport(
        total_documents=len(doc_reports),
        total_evaluable_fields=total_eval,
        total_matched_fields=total_matched,
        overall_accuracy_percent=overall_acc,
        document_reports=doc_reports,
    )

    ledger_path = args.extracted_dir / "llm_usage_ledger.jsonl"
    ledger_stats = get_ledger_totals(ledger_path)

    # Write output files
    args.reports_dir.mkdir(parents=True, exist_ok=True)
    timestamp_slug = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    md_file = args.reports_dir / f"eval_{timestamp_slug}.md"
    json_file = args.reports_dir / f"eval_{timestamp_slug}.json"

    md_content = generate_markdown_report(eval_report, ledger_stats, args.tolerance)
    with open(md_file, "w", encoding="utf-8") as f:
        f.write(md_content)

    with open(json_file, "w", encoding="utf-8") as f:
        f.write(eval_report.model_dump_json(indent=2))

    print("\n=================================================================")
    print("EVALUATION SUMMARY")
    print("=================================================================")
    print(f"Total Documents:  {eval_report.total_documents}")
    print(f"Fields Evaluated: {eval_report.total_evaluable_fields}")
    print(f"Fields Matched:   {eval_report.total_matched_fields}")
    print(f"Overall Accuracy: {eval_report.overall_accuracy_percent:.2f}%")
    print(f"Reports Written:  {md_file}")
    print(f"                  {json_file}")
    print("=================================================================")

    return 0


if __name__ == "__main__":
    sys.exit(main())
