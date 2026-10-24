"""Table extraction module using pdfplumber with quality evaluation."""

import contextlib
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pdfplumber

from ipo_pipeline.parsing.models import ParseWarning, Table


class TableExtractor:
    """Extracts structured tables from PDF pages with quality assessment."""

    def __init__(self, min_rows: int = 2, min_cols: int = 2) -> None:
        self.min_rows = min_rows
        self.min_cols = min_cols

    def extract_tables_from_pages(
        self,
        file_path: Path,
        target_pages: Iterable[int] | None = None,
        page_labels: dict[int, str | None] | None = None,
    ) -> tuple[list[Table], list[ParseWarning]]:
        """Extract structured tables from specified pages or all pages.

        target_pages: 1-based page numbers to extract tables from.
        """
        tables: list[Table] = []
        warnings: list[ParseWarning] = []
        page_set = set(target_pages) if target_pages is not None else None
        labels = page_labels or {}

        try:
            with pdfplumber.open(str(file_path)) as pdf:
                for idx, page in enumerate(pdf.pages):
                    page_num = idx + 1
                    if page_set is not None and page_num not in page_set:
                        continue

                    printed_label = labels.get(page_num)
                    page_tables = self._extract_page_tables(
                        page, page_num, printed_label
                    )
                    tables.extend(page_tables)

        except Exception as e:
            warnings.append(
                ParseWarning(
                    code="TABLE_EXTRACTION_FAILED",
                    message=f"pdfplumber table extraction failed on {file_path.name}: {e}",
                    severity="warning",
                )
            )

        return tables, warnings

    def _extract_page_tables(
        self, page: Any, page_num: int, printed_label: str | None
    ) -> list[Table]:
        extracted: list[Table] = []
        try:
            raw_tables = page.extract_tables()
            if not raw_tables:
                return extracted

            for raw_table in raw_tables:
                if not raw_table or len(raw_table) < self.min_rows:
                    continue

                # Filter and normalize rows
                cleaned_rows: list[list[str | None]] = []
                for row in raw_table:
                    if not row:
                        continue
                    cleaned_row = [
                        cell.strip() if isinstance(cell, str) else None for cell in row
                    ]
                    cleaned_rows.append(cleaned_row)

                if len(cleaned_rows) < self.min_rows:
                    continue

                num_cols = max(len(r) for r in cleaned_rows)
                if num_cols < self.min_cols:
                    continue

                # Assess quality
                first_row = cleaned_rows[0]
                non_empty_headers = sum(
                    1 for c in first_row if c is not None and c != ""
                )
                is_low_quality = non_empty_headers < (num_cols // 2)

                headers = [c or f"Col_{i + 1}" for i, c in enumerate(first_row)]
                body_rows = cleaned_rows[1:]

                quality = "low" if is_low_quality else "normal"
                raw_text_fallback = page.extract_text() if is_low_quality else None

                extracted.append(
                    Table(
                        page_number=page_num,
                        printed_page_label=printed_label,
                        headers=headers,
                        rows=body_rows,
                        quality=quality,
                        raw_text=raw_text_fallback,
                    )
                )

        except Exception:
            # Fall back to raw text with low quality indicator; do not guess cell contents
            fallback_text = None
            with contextlib.suppress(Exception):
                fallback_text = page.extract_text()

            extracted.append(
                Table(
                    page_number=page_num,
                    printed_page_label=printed_label,
                    headers=[],
                    rows=[],
                    quality="low",
                    raw_text=fallback_text,
                )
            )

        return extracted
