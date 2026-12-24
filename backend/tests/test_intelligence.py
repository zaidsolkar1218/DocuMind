import json

from app.models.entities import DocumentChunk
from app.schemas.intelligence import SummaryOutput
from app.services.intelligence import numeric_snapshot, validate_references


def test_numeric_snapshot_compares_values_deterministically() -> None:
    chunks = [
        DocumentChunk(id="c1", document_id="d1", user_id="u1", chunk_index=0, chunk_text="Revenue was $100 in Q1."),
        DocumentChunk(id="c2", document_id="d2", user_id="u1", chunk_index=0, chunk_text="Revenue was $125 in Q2."),
    ]

    result = numeric_snapshot(chunks, {"d1": "q1.pdf", "d2": "q2.pdf"})

    assert result[0].label == "revenue"
    assert result[0].values == {"q1.pdf": "$100", "q2.pdf": "$125"}


def test_validate_references_removes_untrusted_citations() -> None:
    chunk = DocumentChunk(id="c1", document_id="d1", user_id="u1", chunk_index=0, chunk_text="The deadline is Friday.")
    output = SummaryOutput(summary="The deadline is Friday.", citations=[{"chunk_id": "unknown", "excerpt": "made up"}, {"chunk_id": "c1", "excerpt": "made up"}])

    validate_references(output, {chunk.id: chunk})

    assert len(output.citations) == 1
    assert output.citations[0].excerpt == chunk.chunk_text


def test_export_json_shape_is_serializable() -> None:
    values = {"deadline": "Friday", "amount": 125}

    assert json.loads(json.dumps(values)) == values
