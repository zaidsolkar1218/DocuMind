from pathlib import Path

import pandas as pd

from app.document_processing.types import ExtractedDocument, ExtractedUnit
from app.document_processing.utils import normalize_text


def extract_csv(path: Path) -> ExtractedDocument:
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    return _frame_to_document(frame, path.stem)


def extract_xlsx(path: Path) -> ExtractedDocument:
    workbook = pd.ExcelFile(path)
    units: list[ExtractedUnit] = []
    for index, sheet_name in enumerate(workbook.sheet_names, start=1):
        frame = pd.read_excel(path, sheet_name=sheet_name, dtype=str, keep_default_na=False)
        document = _frame_to_document(frame, sheet_name, unit_number=index)
        units.extend(document.units)
    return ExtractedDocument(units=units, warnings=[])


def _frame_to_document(frame: pd.DataFrame, title: str, unit_number: int = 1) -> ExtractedDocument:
    if frame.empty:
        text = ""
    else:
        text = frame.to_csv(index=False, lineterminator="\n")
    unit = ExtractedUnit("sheet", unit_number, normalize_text(text), title=title, metadata={"sheet_name": title, "row_count": len(frame), "column_count": len(frame.columns)})
    return ExtractedDocument(units=[unit])

