from pathlib import Path

import fitz

from app.document_processing.adapters.pdf import extract_pdf
from app.document_processing.adapters.plain import extract_txt
from app.document_processing.adapters.spreadsheets import extract_csv


def test_text_extractor_preserves_content() -> None:
    path = Path("processing-test.txt")
    path.write_text("Heading\n\nImportant   text", encoding="utf-8")
    try:
        result = extract_txt(path)
        assert result.units[0].text == "Heading\n\nImportant text"
        assert result.units[0].unit_type == "document"
    finally:
        path.unlink(missing_ok=True)


def test_csv_extractor_preserves_headers_and_rows() -> None:
    path = Path("processing-test.csv")
    path.write_text("name,value\nalpha,10\nbeta,20\n", encoding="utf-8")
    try:
        result = extract_csv(path)
        assert result.units[0].unit_type == "sheet"
        assert "name,value" in result.units[0].text
        assert "alpha,10" in result.units[0].text
        assert result.units[0].metadata["row_count"] == 2
    finally:
        path.unlink(missing_ok=True)


def test_pdf_extractor_preserves_page_reference() -> None:
    path = Path("processing-test.pdf")
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "DocuMind page one")
    path.write_bytes(pdf.tobytes())
    pdf.close()
    try:
        result = extract_pdf(path)
        assert len(result.units) == 1
        assert result.units[0].unit_type == "page"
        assert result.units[0].unit_number == 1
        assert "DocuMind page one" in result.units[0].text
    finally:
        path.unlink(missing_ok=True)

