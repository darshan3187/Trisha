"""Command line interface for metrics calculation pipeline."""

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

from ipo_pipeline.extraction.schema import ExtractionOutput
from ipo_pipeline.metrics.calculator import MetricsCalculator


def main(args: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ipo_pipeline.metrics",
        description="Compute standardized valuation multiples, financial health ratios, and issue structure shares.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_cmd = subparsers.add_parser(
        "run", help="Calculate metrics for an extracted document"
    )
    run_cmd.add_argument("target", help="Document hash (or path to extraction.json)")
    run_cmd.add_argument(
        "--price",
        type=Decimal,
        default=None,
        help="Optional explicit issue price override (for DRHP valuation scenario analysis)",
    )
    run_cmd.add_argument(
        "--data-dir",
        type=Path,
        default=Path("data/extracted"),
        help="Root directory for extracted data",
    )

    parsed = parser.parse_args(args)

    if parsed.command == "run":
        target = Path(parsed.target)
        data_dir = parsed.data_dir

        if not data_dir.exists() and (Path("..") / data_dir).exists():
            data_dir = Path("..") / data_dir

        if target.is_file():
            extraction_file = target
        else:
            extraction_file = data_dir / parsed.target / "extraction.json"
            if not extraction_file.exists() and (Path("..") / extraction_file).exists():
                extraction_file = Path("..") / extraction_file

        if not extraction_file.exists():
            print(
                f"Error: Extraction file not found at {extraction_file}",
                file=sys.stderr,
            )
            return 1

        with open(extraction_file, encoding="utf-8") as f:
            extraction_data = json.load(f)

        extraction_obj = ExtractionOutput.model_validate(extraction_data)

        calc = MetricsCalculator()
        output = calc.calculate_all(extraction_obj, user_supplied_price=parsed.price)

        saved_path = calc.save(output, data_dir)

        print(f"Metrics computation complete for Document ID: {output.document_id}")
        print(f"Formula Version: {output.formula_version}")
        print("\n--- Key Computed Financial Metrics ---")
        val = output.valuation
        print(
            f"  P/E Ratio (Diluted): {val.pe_ratio_diluted.value or '(price not available)'} {val.pe_ratio_diluted.unit or ''}"
        )
        print(
            f"  P/B Ratio (Stated):  {val.pb_ratio_stated_nav.value or '(price not available)'} {val.pb_ratio_stated_nav.unit or ''}"
        )
        health = output.financial_health
        print(
            f"  Debt-to-Equity:      {health.debt_to_equity.value or '(data missing)'} {health.debt_to_equity.unit or ''}"
        )
        print(
            f"  Return on Equity:    {health.return_on_equity_closing.value or '(data missing)'} {health.return_on_equity_closing.unit or ''}"
        )
        print(
            f"  Net Profit Margin:   {health.net_profit_margin.value or '(data missing)'} {health.net_profit_margin.unit or ''}"
        )
        print(
            f"  Revenue YoY Growth:  {health.revenue_growth_yoy.value or '(data missing)'} {health.revenue_growth_yoy.unit or ''}"
        )
        print(
            f"  PAT YoY Growth:      {health.pat_growth_yoy.value or '(data missing)'} {health.pat_growth_yoy.unit or ''}"
        )
        struct = output.issue_structure
        print(
            f"  Fresh Issue Share:   {struct.fresh_issue_share_percent.value or '(data missing)'} {struct.fresh_issue_share_percent.unit or ''}"
        )
        print(
            f"  OFS Share:           {struct.ofs_share_percent.value or '(data missing)'} {struct.ofs_share_percent.unit or ''}"
        )
        print(f"\nSaved to: {saved_path}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
