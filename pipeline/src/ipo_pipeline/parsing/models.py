"""Pydantic data models for the document parsing stage."""

from pydantic import BaseModel, Field


class ParseWarning(BaseModel):
    """Warning produced during parsing, section detection, or table extraction."""

    code: str
    message: str
    page: int | None = None
    severity: str = "warning"


class Table(BaseModel):
    """Structured representation of an extracted table."""

    page_number: int = Field(
        ..., description="1-based physical PDF page index where the table appears"
    )
    printed_page_label: str | None = Field(
        default=None,
        description="Printed or logical page number from PDF metadata if available",
    )
    headers: list[str] = Field(
        default_factory=list, description="Column header strings"
    )
    rows: list[list[str | None]] = Field(
        default_factory=list, description="Table body row cell values"
    )
    quality: str = Field(
        default="normal",
        description="'normal' if cleanly extracted, 'low' if unformatted or fallback",
    )
    raw_text: str | None = Field(
        default=None,
        description="Raw text fallback for the table region if extraction is low quality",
    )


class PageText(BaseModel):
    """Per-page extracted text and metadata."""

    page_number: int = Field(..., description="1-based physical page index in the PDF")
    printed_page_label: str | None = Field(
        default=None,
        description="Printed or labeled page number from the document if present",
    )
    text: str = Field(..., description="Extracted textual content of the page")
    char_count: int = Field(..., description="Character length of extracted text")
    has_extractable_text: bool = Field(
        ..., description="True if text exceeds minimum threshold"
    )
    needs_ocr: bool = Field(
        default=False,
        description="True if page has insufficient or zero extractable text",
    )
    source: str = Field(
        default="pymupdf",
        description="Source of extracted text ('pymupdf' or 'ocr')",
    )
    confidence: float = Field(
        default=1.0,
        description="Confidence score between 0.0 and 1.0 for extraction quality",
    )


class Section(BaseModel):
    """Identified section boundary within the offer document."""

    name: str = Field(
        ...,
        description="Canonical identifier (e.g., 'risk_factors', 'objects_of_issue')",
    )
    title: str = Field(
        ..., description="Actual heading text detected on the page or in TOC"
    )
    start_page: int = Field(
        ..., description="1-based physical page number where section begins"
    )
    end_page: int = Field(
        ..., description="1-based physical page number where section ends"
    )
    detection_method: str = Field(
        ..., description="'toc', 'regex', 'keyword', or 'provisional_fallback'"
    )
    confidence: str = Field(
        ..., description="Confidence level: 'high', 'medium', or 'low'"
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Any detection anomalies or boundary ambiguities",
    )


class Chunk(BaseModel):
    """Page-level text chunk preserving citation metadata for downstream processing."""

    chunk_id: str = Field(..., description="Deterministic unique chunk identifier")
    document_id: str = Field(..., description="SHA-256 hash of the parent PDF")
    section_name: str = Field(..., description="Canonical section identifier")
    chunk_index: int = Field(..., description="0-based sequence index within section")
    page_start: int = Field(..., description="1-based page number where chunk starts")
    page_end: int = Field(..., description="1-based page number where chunk ends")
    text: str = Field(..., description="Chunk text content")
    tables: list[Table] = Field(
        default_factory=list,
        description="Associated structured tables located on these pages",
    )
    char_count: int = Field(..., description="Character count of chunk text")


class ParsedDocument(BaseModel):
    """Complete structured output of the PDF parsing pipeline stage."""

    document_id: str = Field(..., description="SHA-256 hex digest of the raw PDF file")
    file_name: str = Field(..., description="Original filename")
    file_size_bytes: int = Field(..., description="File size in bytes")
    page_count: int = Field(..., description="Total physical pages")
    pages: list[PageText] = Field(
        default_factory=list, description="Per-page extracted text"
    )
    sections: list[Section] = Field(
        default_factory=list, description="Detected section boundaries"
    )
    tables: list[Table] = Field(
        default_factory=list, description="Extracted structured tables"
    )
    chunks: list[Chunk] = Field(
        default_factory=list, description="Page-level text chunks"
    )
    warnings: list[ParseWarning] = Field(
        default_factory=list, description="Warnings encountered during parsing"
    )
    metadata: dict[str, str] = Field(
        default_factory=dict, description="Document metadata"
    )
