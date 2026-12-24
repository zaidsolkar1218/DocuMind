from pathlib import Path

from app.document_processing.adapters.images import extract_image
from app.document_processing.adapters.office import extract_docx, extract_pptx
from app.document_processing.adapters.pdf import extract_pdf
from app.document_processing.adapters.plain import extract_txt
from app.document_processing.adapters.spreadsheets import extract_csv, extract_xlsx
from app.document_processing.types import ExtractedDocument

EXTRACTORS = {"pdf": extract_pdf, "docx": extract_docx, "pptx": extract_pptx, "txt": extract_txt, "csv": extract_csv, "xlsx": extract_xlsx, "jpg": extract_image, "jpeg": extract_image, "png": extract_image}


def extract_file(path: Path, extension: str) -> ExtractedDocument:
    extractor = EXTRACTORS.get(extension.lower())
    if not extractor:
        return ExtractedDocument(warnings=[f"No extractor is registered for .{extension} files."])
    try:
        return extractor(path)
    except Exception as error:
        return ExtractedDocument(warnings=[f"Extraction failed: {error.__class__.__name__}."])

