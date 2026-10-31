"""CLI runner for deterministic red flag screening."""

import argparse
import sys
from pathlib import Path

from ipo_pipeline.extraction.schema import ExtractionOutput
from ipo_pipeline.metrics.models import MetricsOutput
from ipo_pipeline.risk.flags import RedFlagEngine
from ipo_pipeline.validation.models import ValidationOutput


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="ipo_pipeline.risk",
        description="Run deterministic red flag screening on an extracted and validated IPO document.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_cmd = subparsers.add_parser("run", help="Screen red flags for a document")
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
        help="Path to custom risk_rules.yaml configuration",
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
        val_file = doc_dir / "validation.json"
        met_file = doc_dir / "metrics.json"

        if not ext_file.exists():
            print(f"Error: extraction.json not found in {doc_dir}", file=sys.stderr)
            return 1

        try:
            with open(ext_file, encoding="utf-8") as f:
                extraction = ExtractionOutput.model_validate_json(f.read())

            validation = None
            if val_file.exists():
                with open(val_file, encoding="utf-8") as f:
                    validation = ValidationOutput.model_validate_json(f.read())
            else:
                from ipo_pipeline.validation.validator import ValidationPipeline

                validation = ValidationPipeline().validate(extraction)

            metrics = None
            if met_file.exists():
                with open(met_file, encoding="utf-8") as f:
                    metrics = MetricsOutput.model_validate_json(f.read())
            else:
                from ipo_pipeline.metrics.calculator import MetricsCalculator

                metrics = MetricsCalculator().calculate(extraction)

            engine = RedFlagEngine(config_path=args.config)
            output = engine.evaluate(extraction, validation, metrics)

            out_file = doc_dir / "flags.json"
            with open(out_file, "w", encoding="utf-8") as f:
                f.write(output.model_dump_json(indent=2))

            print(f"Red flag screening complete for Document ID: {output.document_id}")
            print(f"Rules Version: {output.rules_version}")
            print("Flag Summary:")
            print(f"  - High Attention: {output.counts.get('high_attention', 0)}")
            print(f"  - Attention:      {output.counts.get('attention', 0)}")
            print(f"  - Informational:  {output.counts.get('info', 0)}")
            print(f"Saved to: {out_file}")
            return 0
        except Exception as e:
            print(f"Error executing red flag screening: {e}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
