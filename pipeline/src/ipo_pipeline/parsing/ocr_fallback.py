"""OCR fallback handler for scanned or image-based pages."""

import io
from pathlib import Path
from typing import Any

from ipo_pipeline.parsing.models import PageText, ParseWarning


class OCRFallbackHandler:
    """Manages detection of unscannable pages and optional OCR execution."""

    def __init__(
        self, ocr_enabled: bool = False, min_chars_threshold: int = 50
    ) -> None:
        self.ocr_enabled = ocr_enabled
        self.min_chars_threshold = min_chars_threshold
        self._tesseract_available: bool | None = None

    def is_tesseract_available(self) -> bool:
        """Check if pytesseract and tesseract executable are available on the host system."""
        if self._tesseract_available is not None:
            return self._tesseract_available

        try:
            import pytesseract

            # Test by asking pytesseract for version
            _ = pytesseract.get_tesseract_version()
            self._tesseract_available = True
        except Exception:
            self._tesseract_available = False

        return self._tesseract_available

    def process_pages(
        self,
        file_path: Path,
        pages: list[PageText],
    ) -> tuple[list[PageText], list[ParseWarning]]:
        """Evaluate pages flagged as needs_ocr and optionally execute OCR if enabled."""
        warnings: list[ParseWarning] = []
        processed_pages: list[PageText] = []

        unscannable_pages = [p for p in pages if p.needs_ocr]
        if not unscannable_pages:
            return pages, warnings

        if not self.ocr_enabled:
            for p in unscannable_pages:
                warnings.append(
                    ParseWarning(
                        code="OCR_DISABLED",
                        message=f"Page {p.page_number} has low text ({p.char_count} chars); OCR is disabled by configuration",
                        page=p.page_number,
                        severity="info",
                    )
                )
            return pages, warnings

        # OCR is enabled; verify tesseract binary
        tesseract_ready = self.is_tesseract_available()
        if not tesseract_ready:
            warnings.append(
                ParseWarning(
                    code="TESSERACT_NOT_AVAILABLE",
                    message="OCR is enabled in configuration, but Tesseract OCR executable was not found on system PATH",
                    severity="warning",
                )
            )
            return pages, warnings

        # Run OCR via fitz pixmap + pytesseract
        import pymupdf as fitz
        from PIL import Image

        doc = None
        try:
            doc = fitz.open(str(file_path))
            for page_obj in pages:
                if not page_obj.needs_ocr:
                    processed_pages.append(page_obj)
                    continue

                page_index = page_obj.page_number - 1
                try:
                    fitz_page = doc[page_index]
                    pix = fitz_page.get_pixmap(dpi=150)
                    img = Image.open(io.BytesIO(pix.tobytes("png")))

                    import pytesseract

                    ocr_text: Any = pytesseract.image_to_string(img)
                    text_str = str(ocr_text).strip() if ocr_text else ""

                    if text_str:
                        processed_pages.append(
                            PageText(
                                page_number=page_obj.page_number,
                                printed_page_label=page_obj.printed_page_label,
                                text=text_str,
                                char_count=len(text_str),
                                has_extractable_text=len(text_str)
                                >= self.min_chars_threshold,
                                needs_ocr=len(text_str) < self.min_chars_threshold,
                                source="ocr",
                                confidence=0.7,  # Lower confidence for OCR text
                            )
                        )
                    else:
                        processed_pages.append(page_obj)
                except Exception as ex:
                    warnings.append(
                        ParseWarning(
                            code="OCR_EXECUTION_ERROR",
                            message=f"OCR execution failed on page {page_obj.page_number}: {ex}",
                            page=page_obj.page_number,
                            severity="warning",
                        )
                    )
                    processed_pages.append(page_obj)

            return processed_pages, warnings
        finally:
            if doc is not None:
                doc.close()
