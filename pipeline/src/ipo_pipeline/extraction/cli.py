"""Command-line interface for running the extraction pipeline."""

import argparse
import sys
import time
from pathlib import Path

from ipo_pipeline.extraction.extractor import ExtractionPipeline
from ipo_pipeline.parsing.models import ParsedDocument
from ipo_pipeline.parsing.pdf_reader import PDFReader
from ipo_pipeline.parsing.pipeline import ParsingPipeline


def build_parser() -> argparse.ArgumentParser:
    """Construct argument parser for extraction CLI."""
    parser = argparse.ArgumentParser(
        prog="ipo_pipeline.extraction",
        description="Extract structured financial and issue data from parsed DRHP/RHP documents.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_cmd = subparsers.add_parser(
        "run", help="Run structured LLM extraction on a parsed document or PDF"
    )
    run_cmd.add_argument(
        "target",
        type=str,
        help="Path to PDF file or SHA-256 document hash",
    )
    run_cmd.add_argument(
        "--force",
        action="store_true",
        default=False,
        help="Force re-extraction even if valid cached output exists",
    )
    run_cmd.add_argument(
        "--out-dir",
        type=Path,
        default=Path("data/extracted"),
        help="Directory where parsed and extracted artifacts are stored",
    )

    return parser


def main(args: list[str] | None = None) -> int:
    """CLI execution entrypoint."""
    parser = build_parser()
    parsed_args = parser.parse_args(args)

    if parsed_args.command == "run":
        target_str: str = parsed_args.target
        target_path = Path(target_str)
        out_root: Path = parsed_args.out_dir
        force: bool = parsed_args.force

        # Resolve out_root if running from a subdirectory (e.g., pipeline/)
        if not out_root.exists() and (Path("..") / out_root).exists():
            out_root = Path("..") / out_root

        # Resolve target_path if running from a subdirectory
        if not target_path.exists() and (Path("..") / target_str).exists():
            target_path = Path("..") / target_str

        start_time = time.perf_counter()

        parsed_doc: ParsedDocument | None = None

        if target_str.lower().endswith(".pdf"):
            if not target_path.exists():
                print(f"Error: PDF file not found at '{target_str}'.", file=sys.stderr)
                return 1

            doc_hash = PDFReader.compute_sha256(target_path)
            parsed_json_path = out_root / doc_hash / "parsed_document.json"

            if parsed_json_path.exists():
                with open(parsed_json_path, encoding="utf-8") as f:
                    parsed_doc = ParsedDocument.model_validate_json(f.read())
            else:
                # Parse on the fly
                parser_pipeline = ParsingPipeline()
                parsed_doc = parser_pipeline.parse(target_path)
                # save parsed json
                doc_out_dir = out_root / doc_hash
                doc_out_dir.mkdir(parents=True, exist_ok=True)
                with open(
                    doc_out_dir / "parsed_document.json", "w", encoding="utf-8"
                ) as f:
                    f.write(parsed_doc.model_dump_json(indent=2))

        else:
            # Assume target_str is a document hash
            doc_hash = target_str
            parsed_json_path = out_root / doc_hash / "parsed_document.json"
            if not parsed_json_path.exists():
                print(
                    f"Error: No parsed document found for hash '{doc_hash}' at {parsed_json_path}. "
                    "Run parsing first or provide a PDF file path.",
                    file=sys.stderr,
                )
                return 1

            with open(parsed_json_path, encoding="utf-8") as f:
                parsed_doc = ParsedDocument.model_validate_json(f.read())

        extractor = ExtractionPipeline(output_dir=out_root)
        output = extractor.extract(parsed_doc, force=force)

        elapsed = time.perf_counter() - start_time

        print(f"Extraction complete for Document ID: {output.document_id}")
        print(f"Schema Version: {output.schema_version}")
        print("Group Statuses:")
        for group, status in output.group_status.items():
            print(f"  - {group}: {status}")
        print(f"Citation verification warnings: {len(output.verification_warnings)}")
        print(f"Duration: {elapsed:.2f}s")
        print(f"Saved to: {out_root / output.document_id / 'extraction.json'}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
