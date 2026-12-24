from pathlib import Path

from app.document_processing.types import ExtractedDocument, ExtractedUnit
from app.document_processing.utils import normalize_text


def extract_image(path: Path) -> ExtractedDocument:
    try:
        import pytesseract
        from PIL import Image

        text = normalize_text(pytesseract.image_to_string(Image.open(path)))
        return ExtractedDocument([ExtractedUnit("image", 1, text, metadata={"image_name": path.name})])
    except Exception as error:
        warning = f"OCR unavailable for image: {error.__class__.__name__}."
        return ExtractedDocument([ExtractedUnit("image", 1, "", metadata={"image_name": path.name}, warnings=[warning])], [warning])

