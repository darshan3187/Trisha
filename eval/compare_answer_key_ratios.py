"""Optional utility script to compare metrics computed from answer keys vs extracted metrics.

Allows human analysts to verify whether any discrepancy originates from extraction errors
or from formula calculations. Never alters answer keys or extraction files.
"""

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

import yaml
from ipo_pipeline.units import normalize_to_canonical


def main(args: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare metrics computed from human answer keys vs pipeline extracted metrics."
    )
    parser.add_argument(
        "--answer-key",
        type=Path,
        default=Path("eval/answer_keys/jio_ipo.yaml"),
        help="Path to human answer key YAML",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("data/extracted"),
        help="Directory containing extracted JSON outputs",
    )
    parsed = parser.parse_args(args)

    key_path: Path = parsed.answer_key
    if not key_path.exists() and (Path("..") / key_path).exists():
        key_path = Path("..") / key_path

    if not key_path.exists():
        print(f"Error: Answer key not found at {key_path}", file=sys.stderr)
        return 1

    with open(key_path, "r", encoding="utf-8") as f:
        key_data = yaml.safe_load(f)

    doc_id = key_data.get("document_id")
    if not doc_id:
        print("Error: Answer key missing document_id", file=sys.stderr)
        return 1

    data_dir: Path = parsed.data_dir
    if not data_dir.exists() and (Path("..") / data_dir).exists():
        data_dir = Path("..") / data_dir

    metrics_file = data_dir / doc_id / "metrics.json"
    if not metrics_file.exists() and (Path("..") / metrics_file).exists():
        metrics_file = Path("..") / metrics_file

    print("=================================================================")
    print(f"ANSWER KEY RATIO AUDITOR: {key_data.get('document_name', doc_id)}")
    print("=================================================================")

    # 1. Compute ground-truth ratios from answer key
    fin_list = key_data.get("financials", [])
    if not fin_list:
        print("No financials found in answer key to audit.")
        return 0

    latest_fin = fin_list[0]
    rev_node = latest_fin.get("revenue_from_operations", {})
    pat_node = latest_fin.get("profit_after_tax", {})
    nw_node = latest_fin.get("net_worth", {})
    debt_node = latest_fin.get("total_borrowings", {})

    rev_val = rev_node.get("value")
    pat_val = pat_node.get("value")
    nw_val = nw_node.get("value")
    debt_val = debt_node.get("value")

    print(f"Ground Truth Figures for {latest_fin.get('period', 'Latest')}:")
    print(f"  Revenue:  {rev_val} {rev_node.get('unit', '')}")
    print(f"  PAT:      {pat_val} {pat_node.get('unit', '')}")

    if rev_val and pat_val:
        try:
            norm_rev = normalize_to_canonical(rev_val, rev_node.get("unit"))
            norm_pat = normalize_to_canonical(pat_val, pat_node.get("unit"))
            if norm_rev and norm_pat and norm_rev.canonical_value > 0:
                calc_npm = round(
                    (norm_pat.canonical_value / norm_rev.canonical_value)
                    * Decimal(100),
                    2,
                )
                print(f"  -> Hand-audited Net Profit Margin: {calc_npm}%")
        except (TypeError, ValueError, ZeroDivisionError) as e:
            print(f"  Could not compute answer key NPM: {e}")

    if nw_val and debt_val:
        try:
            norm_debt = normalize_to_canonical(debt_val, debt_node.get("unit"))
            norm_nw = normalize_to_canonical(nw_val, nw_node.get("unit"))
            if norm_debt and norm_nw and norm_nw.canonical_value > 0:
                calc_de = round(norm_debt.canonical_value / norm_nw.canonical_value, 2)
                print(f"  -> Hand-audited Debt-to-Equity: {calc_de}")
        except (TypeError, ValueError, ZeroDivisionError) as e:
            print(f"  Could not compute answer key Debt-to-Equity: {e}")

    # 2. Compare against pipeline metrics if metrics.json exists
    if metrics_file.exists():
        with open(metrics_file, "r", encoding="utf-8") as f:
            met_data = json.load(f)
        pipeline_npm = (
            met_data.get("financial_health", {})
            .get("net_profit_margin", {})
            .get("value")
        )
        print(f"\nPipeline Extracted Metrics ({metrics_file.name}):")
        print(f"  Pipeline Net Profit Margin: {pipeline_npm}%")
    else:
        print(
            f"\nPipeline metrics file not yet generated at {metrics_file}. Run metrics CLI first."
        )

    print("=================================================================")
    return 0


if __name__ == "__main__":
    sys.exit(main())
