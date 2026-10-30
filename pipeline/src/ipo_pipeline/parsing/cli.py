"""Command-line interface for running the PDF parsing pipeline."""

import argparse
import sys
import time
from pathlib import Path

from ipo_pipeline.parsing.chunker import DocumentChunker
from ipo_pipeline.parsing.ocr_fallback import OCRFallbackHandler
from ipo_pipeline.parsing.pdf_reader import PDFReader
from ipo_pipeline.parsing.pipeline import ParsingPipeline
from ipo_pipeline.parsing.section_detector import SectionDetector
from ipo_pipeline.parsing.table_extractor import TableExtractor


def build_parser() -> argparse.ArgumentParser:
    """Construct command line arguments."""
    parser = argparse.ArgumentParser(
        prog="ipo_pipeline.parsing",
        description="IPO Analyzer PDF parsing stage: parses PDF into structured sections, tables, and chunks.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    parse_cmd = subparsers.add_parser("parse", help="Parse a single PDF offer document")
    parse_cmd.add_argument("pdf_path", type=Path, help="Path to the PDF file to parse")
    parse_cmd.add_argument(
        "--out",
        "--out-dir",
        type=Path,
        default=Path("data/extracted"),
        dest="out_dir",
        help="Root directory for extracted JSON outputs (default: data/extracted)",
    )
    parse_cmd.add_argument(
        "--max-pages",
        type=int,
        default=1000,
        help="Maximum allowed page count (default: 1000)",
    )
    parse_cmd.add_argument(
        "--max-size-mb",
        type=int,
        default=100,
        help="Maximum allowed file size in MB (default: 100)",
    )
    parse_cmd.add_argument(
        "--enable-ocr",
        action="store_true",
        default=False,
        help="Enable Tesseract OCR fallback for pages with low text (default: False)",
    )

    return parser


def main(args: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    parsed_args = parser.parse_args(args)

    if parsed_args.command == "parse":
        pdf_path: Path = parsed_args.pdf_path
        out_root: Path = parsed_args.out_dir

        if not pdf_path.exists() and (Path("..") / pdf_path).exists():
            pdf_path = Path("..") / pdf_path

        if not Path(".git").exists() and (Path("..") / out_root).exists():
            out_root = Path("..") / out_root

        if not pdf_path.exists():
            print(f"Error: PDF file '{pdf_path}' does not exist.", file=sys.stderr)
            return 1

        start_time = time.perf_counter()

        reader = PDFReader(
            max_file_size_bytes=parsed_args.max_size_mb * 1024 * 1024,
            max_pages=parsed_args.max_pages,
        )
        pipeline = ParsingPipeline(
            reader=reader,
            table_extractor=TableExtractor(),
            section_detector=SectionDetector(),
            chunker=DocumentChunker(),
            ocr_handler=OCRFallbackHandler(ocr_enabled=parsed_args.enable_ocr),
        )

        try:
            parsed_doc = pipeline.parse(pdf_path)
        except Exception as e:
            print(f"Parsing failed for '{pdf_path.name}': {e}", file=sys.stderr)
            return 1

        elapsed = time.perf_counter() - start_time

        # Write output to <out_dir>/<doc_hash>/parsed_document.json
        doc_out_dir = out_root / parsed_doc.document_id
        doc_out_dir.mkdir(parents=True, exist_ok=True)
        output_file = doc_out_dir / "parsed_document.json"

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(parsed_doc.model_dump_json(indent=2))

        # Safe summary logging without printing full document text
        print(f"Parsed: {parsed_doc.file_name}")
        print(f"Document ID (SHA-256): {parsed_doc.document_id}")
        print(f"Pages: {parsed_doc.page_count}")
        print(f"Sections detected: {len(parsed_doc.sections)}")
        print(f"Tables extracted: {len(parsed_doc.tables)}")
        print(f"Chunks generated: {len(parsed_doc.chunks)}")
        print(f"Warnings: {len(parsed_doc.warnings)}")
        print(f"Duration: {elapsed:.2f}s")
        print(f"Output saved to: {output_file}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
