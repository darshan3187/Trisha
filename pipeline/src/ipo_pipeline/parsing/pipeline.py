"""Complete parsing pipeline coordinating reader, table extraction, section detection, and chunking."""

from pathlib import Path

import pymupdf as fitz

from ipo_pipeline.parsing.chunker import DocumentChunker
from ipo_pipeline.parsing.models import (
    ParsedDocument,
)
from ipo_pipeline.parsing.ocr_fallback import OCRFallbackHandler
from ipo_pipeline.parsing.pdf_reader import PDFReader
from ipo_pipeline.parsing.section_detector import SectionDetector
from ipo_pipeline.parsing.table_extractor import TableExtractor


class ParsingPipeline:
    """Coordinates all sub-modules to produce a fully validated ParsedDocument."""

    def __init__(
        self,
        reader: PDFReader | None = None,
        table_extractor: TableExtractor | None = None,
        section_detector: SectionDetector | None = None,
        chunker: DocumentChunker | None = None,
        ocr_handler: OCRFallbackHandler | None = None,
    ) -> None:
        self.reader = reader or PDFReader()
        self.table_extractor = table_extractor or TableExtractor()
        self.section_detector = section_detector or SectionDetector()
        self.chunker = chunker or DocumentChunker()
        self.ocr_handler = ocr_handler or OCRFallbackHandler()

    def parse(self, file_path: Path) -> ParsedDocument:
        """Parse a PDF document into structured sections, tables, and page-level chunks."""
        file_path = Path(file_path).resolve()
        file_size, doc_hash = self.reader.validate_file(file_path)

        # 1. Read pages and extract outline/TOC using PyMuPDF
        pages, warnings, metadata = self.reader.read_pages(file_path)

        # Extract TOC bookmarks if present
        toc_entries: list[list[int | str]] = []
        doc = None
        try:
            doc = fitz.open(str(file_path))
            toc_entries = doc.get_toc() or []
        except Exception:
            pass
        finally:
            if doc is not None:
                doc.close()

        # 2. Process OCR if needed
        pages, ocr_warnings = self.ocr_handler.process_pages(file_path, pages)
        warnings.extend(ocr_warnings)

        # 3. Detect sections
        sections, sec_warnings = self.section_detector.detect_sections(
            pages=pages, toc=toc_entries
        )
        warnings.extend(sec_warnings)

        # 4. Extract tables (focus on financial, capital, and price basis sections)
        financial_sec_names = {
            "financial_information",
            "capital_structure",
            "basis_for_issue_price",
            "objects_of_issue",
        }
        target_pages: set[int] = set()
        for sec in sections:
            if sec.name in financial_sec_names:
                for p_num in range(sec.start_page, sec.end_page + 1):
                    target_pages.add(p_num)

        # If no specific sections matched, extract from all pages (fallback)
        pages_to_extract = target_pages if target_pages else None
        page_labels = {p.page_number: p.printed_page_label for p in pages}

        tables, tbl_warnings = self.table_extractor.extract_tables_from_pages(
            file_path=file_path,
            target_pages=pages_to_extract,
            page_labels=page_labels,
        )
        warnings.extend(tbl_warnings)

        # 5. Partition sections into citation-preserving chunks
        chunks = self.chunker.chunk_document(
            document_id=doc_hash,
            pages=pages,
            sections=sections,
            tables=tables,
        )

        return ParsedDocument(
            document_id=doc_hash,
            file_name=file_path.name,
            file_size_bytes=file_size,
            page_count=len(pages),
            pages=pages,
            sections=sections,
            tables=tables,
            chunks=chunks,
            warnings=warnings,
            metadata=metadata,
        )
