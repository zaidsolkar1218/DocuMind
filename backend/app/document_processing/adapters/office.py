from pathlib import Path

from docx import Document as WordDocument
from pptx import Presentation

from app.document_processing.types import ExtractedDocument, ExtractedUnit
from app.document_processing.utils import normalize_text


def extract_docx(path: Path) -> ExtractedDocument:
    document = WordDocument(path)
    blocks: list[str] = []
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            blocks.append(paragraph.text)
    for table in document.tables:
        for row in table.rows:
            blocks.append(" | ".join(cell.text.strip() for cell in row.cells))
    text = normalize_text("\n".join(blocks))
    return ExtractedDocument([ExtractedUnit("document", 1, text, metadata={"paragraph_count": len(document.paragraphs), "table_count": len(document.tables)})])


def extract_pptx(path: Path) -> ExtractedDocument:
    presentation = Presentation(path)
    units: list[ExtractedUnit] = []
    for index, slide in enumerate(presentation.slides, start=1):
        blocks: list[str] = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                blocks.append(shape.text)
            if getattr(shape, "has_table", False):
                for row in shape.table.rows:
                    blocks.append(" | ".join(cell.text.strip() for cell in row.cells))
        units.append(ExtractedUnit("slide", index, normalize_text("\n".join(blocks)), metadata={"slide_number": index}))
    return ExtractedDocument(units=units)

