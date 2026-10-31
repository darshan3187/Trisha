"""Command line interface for validation pipeline."""

import argparse
import json
import sys
from pathlib import Path

from ipo_pipeline.extraction.schema import ExtractionOutput
from ipo_pipeline.validation.config import ValidationConfig
from ipo_pipeline.validation.validator import ValidationPipeline


def main(args: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ipo_pipeline.validation",
        description="Run deterministic validation checks on extracted IPO figures.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_cmd = subparsers.add_parser(
        "run", help="Run validation on an extracted document"
    )
    run_cmd.add_argument("target", help="Document hash (or path to extraction.json)")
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

        validator = ValidationPipeline(ValidationConfig())
        output = validator.validate(extraction_obj)

        saved_path = validator.save(output, data_dir)

        print(f"Validation complete for Document ID: {output.document_id}")
        print(f"Overall Valid: {output.is_valid}")
        print(
            f"Confidence Summary: {output.confidence_summary.error_count} Errors, "
            f"{output.confidence_summary.warning_count} Warnings, "
            f"{output.confidence_summary.info_count} Info"
        )
        if output.issues:
            print("\nFindings:")
            for issue in output.issues:
                print(f"  [{issue.severity.upper()}] {issue.id}: {issue.message}")
        print(f"\nSaved to: {saved_path}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
