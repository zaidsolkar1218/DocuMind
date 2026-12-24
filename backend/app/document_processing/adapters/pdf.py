from pathlib import Path

import fitz

from app.document_processing.types import ExtractedDocument, ExtractedUnit
from app.document_processing.utils import normalize_text


def extract_pdf(path: Path) -> ExtractedDocument:
    units: list[ExtractedUnit] = []
    warnings: list[str] = []
    with fitz.open(path) as pdf:
        for index, page in enumerate(pdf, start=1):
            text = normalize_text(page.get_text("text"))
            page_warnings: list[str] = []
            if len(text) < 20:
                ocr_text, ocr_warning = _try_ocr_page(page)
                if ocr_text:
                    text = normalize_text(ocr_text)
                if ocr_warning:
                    page_warnings.append(ocr_warning)
            if not text:
                page_warnings.append("No readable text was extracted from this page.")
            units.append(ExtractedUnit("page", index, text, metadata={"page_number": index}, warnings=page_warnings))
            warnings.extend(f"Page {index}: {warning}" for warning in page_warnings)
    return ExtractedDocument(units=units, warnings=warnings)


def _try_ocr_page(page) -> tuple[str, str | None]:
    try:
        import pytesseract
        from PIL import Image

        pixmap = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
        image = Image.frombytes("RGB", [pixmap.width, pixmap.height], pixmap.samples)
        return pytesseract.image_to_string(image), None
    except Exception as error:
        return "", f"OCR fallback unavailable: {error.__class__.__name__}."

