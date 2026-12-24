from pathlib import Path

from app.document_processing.types import ExtractedDocument, ExtractedUnit
from app.document_processing.utils import normalize_text


def extract_txt(path: Path) -> ExtractedDocument:
    raw = path.read_bytes()
    for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(encoding)
            return ExtractedDocument([ExtractedUnit("document", 1, normalize_text(text), metadata={"encoding": encoding})])
        except UnicodeDecodeError:
            continue
    return ExtractedDocument(warnings=["The text file encoding could not be determined."])

