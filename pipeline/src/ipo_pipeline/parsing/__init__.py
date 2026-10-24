"""Parsing module for IPO Analyzer pipeline.

Extracts text, tables, sections, and page-level chunks from DRHP/RHP PDFs.
"""

from ipo_pipeline.parsing.chunker import DocumentChunker
from ipo_pipeline.parsing.errors import (
    CorruptedPDFError,
    EncryptedPDFError,
    FileSizeLimitError,
    InvalidPDFError,
    PageCountLimitError,
    ParsingError,
)
from ipo_pipeline.parsing.models import (
    Chunk,
    PageText,
    ParsedDocument,
    ParseWarning,
    Section,
    Table,
)
from ipo_pipeline.parsing.ocr_fallback import OCRFallbackHandler
from ipo_pipeline.parsing.pdf_reader import PDFReader
from ipo_pipeline.parsing.pipeline import ParsingPipeline
from ipo_pipeline.parsing.section_detector import SectionDetector
from ipo_pipeline.parsing.table_extractor import TableExtractor

__all__ = [
    "Chunk",
    "CorruptedPDFError",
    "DocumentChunker",
    "EncryptedPDFError",
    "FileSizeLimitError",
    "InvalidPDFError",
    "OCRFallbackHandler",
    "PageCountLimitError",
    "PageText",
    "ParsedDocument",
    "ParseWarning",
    "PDFReader",
    "ParsingError",
    "ParsingPipeline",
    "Section",
    "SectionDetector",
    "Table",
    "TableExtractor",
]
