"""CLI runner for switchable five-factor scorecard evaluation."""

import argparse
import sys
from pathlib import Path

from ipo_pipeline.extraction.schema import ExtractionOutput
from ipo_pipeline.metrics.models import MetricsOutput
from ipo_pipeline.risk.flags import RedFlagEngine
from ipo_pipeline.risk.models import RiskFlagsOutput
from ipo_pipeline.scoring.engine import ScorecardEngine
from ipo_pipeline.validation.validator import ValidationPipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="ipo_pipeline.scoring",
        description="Evaluate switchable five-factor scorecard for an extracted IPO document.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_cmd = subparsers.add_parser("run", help="Calculate scorecard for a document")
    run_cmd.add_argument("target", help="Document hash (or path to doc directory)")
    run_cmd.add_argument(
        "--data-dir",
        type=Path,
        default=Path("data/extracted"),
        help="Root directory for extracted outputs",
    )
    run_cmd.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to custom scoring_rules.yaml configuration",
    )
    run_cmd.add_argument(
        "--mode",
        choices=["facts_only", "full"],
        default=None,
        help="Override SCORING_MODE (default: from config, normally 'facts_only')",
    )

    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.command == "run":
        target_path = Path(args.target)
        if target_path.is_dir():
            doc_dir = target_path
        else:
            doc_dir = args.data_dir / args.target
            if not doc_dir.exists() and (Path("..") / doc_dir).exists():
                doc_dir = Path("..") / doc_dir

        ext_file = doc_dir / "extraction.json"
        met_file = doc_dir / "metrics.json"
        flags_file = doc_dir / "flags.json"

        if not ext_file.exists():
            print(f"Error: extraction.json not found in {doc_dir}", file=sys.stderr)
            return 1

        try:
            with open(ext_file, encoding="utf-8") as f:
                extraction = ExtractionOutput.model_validate_json(f.read())

            if met_file.exists():
                with open(met_file, encoding="utf-8") as f:
                    metrics = MetricsOutput.model_validate_json(f.read())
            else:
                from ipo_pipeline.metrics.calculator import MetricsCalculator

                metrics = MetricsCalculator().calculate(extraction)

            if flags_file.exists():
                with open(flags_file, encoding="utf-8") as f:
                    flags = RiskFlagsOutput.model_validate_json(f.read())
            else:
                val = ValidationPipeline().validate(extraction)
                flags = RedFlagEngine().evaluate(extraction, val, metrics)

            engine = ScorecardEngine(config_path=args.config, scoring_mode=args.mode)
            output = engine.evaluate(extraction, metrics, flags)

            out_file = doc_dir / "scorecard.json"
            with open(out_file, "w", encoding="utf-8") as f:
                f.write(output.model_dump_json(indent=2))

            print(
                f"Scorecard evaluation complete for Document ID: {output.document_id}"
            )
            print(f"Active Mode:   {output.scoring_mode.upper()}")
            print(f"Rules Version: {output.rules_version}")

            if output.scoring_mode == "full" and output.factors:
                print("\nFactor Evaluation Bands:")
                for factor in output.factors:
                    print(
                        f"  - {factor.name:36s}: [{factor.band.upper()}] - {factor.reason}"
                    )
                if output.summary_line:
                    print(f"\nDescriptive Summary: {output.summary_line}")
            else:
                print("\n[FACTS ONLY MODE ACTIVE]")
                print(
                    "Factor concern bands and summary scores are suppressed per regulatory safety policy."
                )
                print(
                    "Underlying metrics and factual indicators are compiled in scorecard.json."
                )

            print(f"\nSaved to: {out_file}")
            return 0
        except Exception as e:
            print(f"Error evaluating scorecard: {e}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
