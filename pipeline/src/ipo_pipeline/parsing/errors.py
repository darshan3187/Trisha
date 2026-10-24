"""Custom exceptions for the PDF parsing stage."""


class ParsingError(Exception):
    """Base exception for all document parsing errors."""


class InvalidPDFError(ParsingError):
    """Raised when the file does not have a valid PDF header/signature."""


class EncryptedPDFError(ParsingError):
    """Raised when the PDF file is password protected or encrypted."""


class FileSizeLimitError(ParsingError):
    """Raised when the PDF file exceeds the configured maximum byte size."""


class PageCountLimitError(ParsingError):
    """Raised when the PDF file exceeds the configured maximum page count."""


class CorruptedPDFError(ParsingError):
    """Raised when the PDF cannot be opened or parsed due to corruption."""


class PageExtractionTimeoutError(ParsingError):
    """Raised when processing a single page exceeds the configured timeout."""
