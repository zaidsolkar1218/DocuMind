import asyncio
import re
from collections.abc import Sequence
from time import perf_counter

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.llm.provider import StructuredLLMResult, get_llm_provider
from app.models import AIUsage, Document, DocumentChunk, ExtractedInformation, User
from app.schemas.intelligence import (
    ComparisonOutput,
    ComparisonResponse,
    ExtractionOutput,
    ExtractionRequest,
    ExtractionResponse,
    NumericComparison,
    SummaryOutput,
    SummaryRequest,
    SummaryResponse,
)


async def owned_document(session: AsyncSession, user: User, document_id: str) -> Document:
    document = await session.scalar(select(Document).where(Document.id == document_id, Document.user_id == user.id))
    if not document:
        raise AppError(404, "document_not_found", "The document was not found.")
    return document


async def owned_chunks(session: AsyncSession, user: User, document_ids: Sequence[str]) -> tuple[list[DocumentChunk], dict[str, str]]:
    documents = list(await session.scalars(select(Document).where(Document.id.in_(document_ids), Document.user_id == user.id)))
    if len(documents) != len(set(document_ids)):
        raise AppError(404, "document_not_found", "One or more selected documents were not found.")
    names = {document.id: document.original_filename for document in documents}
    chunks = list(await session.scalars(select(DocumentChunk).where(DocumentChunk.document_id.in_(names), DocumentChunk.user_id == user.id).order_by(DocumentChunk.document_id, DocumentChunk.chunk_index)))
    if not chunks:
        raise AppError(409, "document_not_indexed", "The selected documents have no searchable chunks yet.")
    return chunks, names


def evidence(chunks: Sequence[DocumentChunk], names: dict[str, str]) -> list[dict[str, str]]:
    return [{"chunk_id": chunk.id, "document_name": names[chunk.document_id], "text": chunk.chunk_text} for chunk in chunks]


def validate_references(output: SummaryOutput | ExtractionOutput | ComparisonOutput, chunks: dict[str, DocumentChunk]) -> None:
    valid = []
    for reference in output.citations:
        chunk = chunks.get(reference.chunk_id)
        if not chunk:
            continue
        if reference.excerpt.strip() not in chunk.chunk_text:
            reference.excerpt = chunk.chunk_text[:1000]
        valid.append(reference)
    output.citations = valid


def numeric_snapshot(chunks: Sequence[DocumentChunk], names: dict[str, str]) -> list[NumericComparison]:
    values: dict[str, dict[str, str]] = {}
    pattern = re.compile(r"(?P<label>[A-Za-z][A-Za-z _-]{2,40})\s*(?:was|is|:|=)\s*(?P<value>[$€£]?\d[\d,.]*%?)", re.IGNORECASE)
    for chunk in chunks:
        for match in pattern.finditer(chunk.chunk_text):
            label = " ".join(match.group("label").split()).lower()
            values.setdefault(label, {})[names[chunk.document_id]] = match.group("value")
    return [NumericComparison(label=label, values=items) for label, items in values.items() if len(items) > 1]


async def _record_usage(session: AsyncSession, user_id: str, result: StructuredLLMResult, started: float) -> None:
    session.add(AIUsage(user_id=user_id, provider="gemini", model=result.model, input_tokens=result.input_tokens, output_tokens=result.output_tokens, request_duration_ms=int((perf_counter() - started) * 1000)))
    await session.commit()


async def summarize_document(session: AsyncSession, user: User, document_id: str, request: SummaryRequest) -> SummaryResponse:
    document = await owned_document(session, user, document_id)
    chunks, names = await owned_chunks(session, user, [document_id])
    groups = [chunks[index:index + 8] for index in range(0, len(chunks), 8)]
    prompt = f"""Create a {request.length} {request.summary_type} summary of {document.original_filename} using only the supplied source chunks. Preserve important names, numbers, conclusions, and uncertainty. Return exact citation excerpts and chunk IDs for important claims.\n\nSources:\n""" + "\n\n".join(f"[SOURCE {chunk.id}] {chunk.chunk_text}" for group in groups for chunk in group)
    started = perf_counter()
    try:
        result = await asyncio.to_thread(get_llm_provider().generate_structured, prompt, SummaryOutput)
    except RuntimeError as error:
        raise AppError(503, "llm_unavailable", str(error)) from error
    output = result.output
    validate_references(output, {chunk.id: chunk for chunk in chunks})
    if not output.citations:
        raise AppError(502, "unverified_summary", "The model returned no verifiable summary citations.")
    await _record_usage(session, user.id, result, started)
    return SummaryResponse(document_id=document_id, document_name=names[document_id], model=result.model, **output.model_dump())


async def extract_information(session: AsyncSession, user: User, document_id: str, request: ExtractionRequest) -> ExtractionResponse:
    await owned_document(session, user, document_id)
    chunks, names = await owned_chunks(session, user, [document_id])
    fields = "\n".join(f"- {name}: {description}" for name, description in request.fields.items())
    prompt = f"""Extract the requested fields from {names[document_id]}. Use null for missing values. Never infer or invent values. Return exact citation excerpts and source chunk IDs.\n\nRequested fields:\n{fields}\n\nSources:\n""" + "\n\n".join(f"[SOURCE {chunk.id}] {chunk.chunk_text}" for chunk in chunks)
    started = perf_counter()
    try:
        result = await asyncio.to_thread(get_llm_provider().generate_structured, prompt, ExtractionOutput)
    except RuntimeError as error:
        raise AppError(503, "llm_unavailable", str(error)) from error
    output = result.output
    output.values = {field: output.values.get(field) for field in request.fields}
    validate_references(output, {chunk.id: chunk for chunk in chunks})
    record = ExtractedInformation(user_id=user.id, document_id=document_id, extraction_type=request.extraction_type, structured_data={"values": output.values, "citations": [citation.model_dump() for citation in output.citations]})
    session.add(record)
    await session.flush()
    await _record_usage(session, user.id, result, started)
    return ExtractionResponse(id=record.id, document_id=document_id, extraction_type=request.extraction_type, created_at=record.created_at.isoformat() if record.created_at else None, **output.model_dump())


async def compare_documents(session: AsyncSession, user: User, document_ids: list[str], focus: str) -> ComparisonResponse:
    chunks, names = await owned_chunks(session, user, document_ids)
    prompt = f"""Compare the following documents. Focus: {focus}. Identify similarities, differences, contradictions, and changes in numerical values. Use only the sources. Return exact citation excerpts and source chunk IDs.\n\n""" + "\n\n".join(f"[SOURCE {chunk.id}] [{names[chunk.document_id]}] {chunk.chunk_text}" for chunk in chunks)
    started = perf_counter()
    try:
        result = await asyncio.to_thread(get_llm_provider().generate_structured, prompt, ComparisonOutput)
    except RuntimeError as error:
        raise AppError(503, "llm_unavailable", str(error)) from error
    output = result.output
    output.numeric_comparison = numeric_snapshot(chunks, names) or output.numeric_comparison
    validate_references(output, {chunk.id: chunk for chunk in chunks})
    if not output.citations:
        raise AppError(502, "unverified_comparison", "The model returned no verifiable comparison citations.")
    await _record_usage(session, user.id, result, started)
    return ComparisonResponse(document_ids=document_ids, model=result.model, **output.model_dump())
