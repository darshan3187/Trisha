"""Secure PDF reader utilizing PyMuPDF with strict limits and signature verification."""

import hashlib
from pathlib import Path
from typing import Any

import pymupdf as fitz

from ipo_pipeline.parsing.errors import (
    CorruptedPDFError,
    EncryptedPDFError,
    FileSizeLimitError,
    InvalidPDFError,
    PageCountLimitError,
)
from ipo_pipeline.parsing.models import PageText, ParseWarning


class PDFReader:
    """Safely opens, validates, and extracts text from PDF documents with strict security controls."""

    def __init__(
        self,
        max_file_size_bytes: int = 100 * 1024 * 1024,  # 100 MB default
        max_pages: int = 1000,  # 1000 pages default
        min_text_chars_per_page: int = 50,
    ) -> None:
        self.max_file_size_bytes = max_file_size_bytes
        self.max_pages = max_pages
        self.min_text_chars_per_page = min_text_chars_per_page

    @staticmethod
    def compute_sha256(file_path: Path) -> str:
        """Compute the SHA-256 hex digest of a file."""
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                hasher.update(chunk)
        return hasher.hexdigest()

    def validate_file(self, file_path: Path) -> tuple[int, str]:
        """Validate file presence, size, and header signature without loading the full document."""
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        file_size = file_path.stat().st_size
        if file_size == 0:
            raise InvalidPDFError(f"File is empty (0 bytes): {file_path.name}")

        if file_size > self.max_file_size_bytes:
            raise FileSizeLimitError(
                f"File size {file_size} bytes exceeds maximum allowed limit of {self.max_file_size_bytes} bytes"
            )

        # Verify %PDF- signature in first 1024 bytes per PDF standard
        with open(file_path, "rb") as f:
            header_sample = f.read(1024)
            if b"%PDF-" not in header_sample:
                raise InvalidPDFError(
                    f"File '{file_path.name}' is not a valid PDF (missing %PDF- header signature)"
                )

        doc_hash = self.compute_sha256(file_path)
        return file_size, doc_hash

    def read_pages(
        self, file_path: Path
    ) -> tuple[list[PageText], list[ParseWarning], dict[str, Any]]:
        """Open PDF safely, extract per-page text, record page numbers and printed labels.

        Never executes embedded scripts or follows links.
        """
        _, _ = self.validate_file(file_path)

        doc = None
        try:
            doc = fitz.open(str(file_path))
        except Exception as e:
            raise CorruptedPDFError(f"Corrupted or unreadable PDF: {e}") from e

        try:
            if doc.is_encrypted:
                raise EncryptedPDFError(
                    f"PDF '{file_path.name}' is encrypted or password-protected"
                )

            page_count = len(doc)
            if page_count > self.max_pages:
                raise PageCountLimitError(
                    f"Document has {page_count} pages, exceeding maximum limit of {self.max_pages}"
                )

            pages: list[PageText] = []
            warnings: list[ParseWarning] = []

            for page_index in range(page_count):
                page = doc[page_index]
                page_num = page_index + 1

                # Extract plain text; never evaluate scripts or annotations
                extracted_text = page.get_text("text") or ""
                # Strip null bytes if present
                clean_text = extracted_text.replace("\x00", "")
                trimmed_len = len(clean_text.strip())

                has_text = trimmed_len >= self.min_text_chars_per_page
                needs_ocr = not has_text

                # Attempt to extract printed or logical page label
                printed_label: str | None = None
                try:
                    raw_label = page.get_label()
                    if raw_label and raw_label.strip():
                        printed_label = raw_label.strip()
                except Exception:
                    printed_label = None

                if needs_ocr:
                    warnings.append(
                        ParseWarning(
                            code="PAGE_INSUFFICIENT_TEXT",
                            message=f"Page {page_num} contains insufficient text ({trimmed_len} chars); flagged for OCR",
                            page=page_num,
                            severity="info",
                        )
                    )

                pages.append(
                    PageText(
                        page_number=page_num,
                        printed_page_label=printed_label,
                        text=clean_text,
                        char_count=len(clean_text),
                        has_extractable_text=has_text,
                        needs_ocr=needs_ocr,
                        source="pymupdf",
                        confidence=1.0 if has_text else 0.0,
                    )
                )

            # Metadata extraction (safe string attributes only)
            doc_metadata: dict[str, Any] = {}
            if doc.metadata:
                for k, v in doc.metadata.items():
                    if isinstance(v, str) and v.strip():
                        doc_metadata[k] = v.strip()

            return pages, warnings, doc_metadata

        finally:
            if doc is not None:
                doc.close()
