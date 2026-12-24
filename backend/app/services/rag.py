import asyncio
from collections.abc import Sequence
from time import perf_counter

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.llm.provider import LLMResult, get_llm_provider
from app.models import AIUsage, DocumentChunk
from app.schemas.rag import CitationResponse, RAGQueryResponse
from app.services.search import semantic_search


def validate_citations(answer: LLMResult, chunks: dict[str, DocumentChunk]) -> list[CitationResponse]:
    validated: list[CitationResponse] = []
    for reference in answer.answer.citations:
        chunk = chunks.get(reference.chunk_id)
        if not chunk:
            continue
        excerpt = reference.excerpt.strip()
        if not excerpt or excerpt not in chunk.chunk_text:
            excerpt = chunk.chunk_text[:1000]
        validated.append(
            CitationResponse(
                chunk_id=chunk.id,
                document_id=chunk.document_id,
                document_name="",
                excerpt=excerpt,
                page_number=chunk.page_number,
                section_title=chunk.section_title,
                source_location={
                    "page_number": chunk.page_number,
                    "section_title": chunk.section_title,
                    "start": chunk.source_start,
                    "end": chunk.source_end,
                },
            )
        )
    return validated


def evidence_from_results(results: Sequence, chunks: dict[str, DocumentChunk]) -> list[dict[str, str]]:
    evidence = []
    for result in results:
        if result.chunk_id not in chunks:
            continue
        evidence.append({"chunk_id": result.chunk_id, "document_name": result.document_name, "text": result.text})
    return evidence


async def answer_question(session: AsyncSession, user_id: str, question: str, top_k: int, document_ids: list[str] | None = None) -> RAGQueryResponse:
    started = perf_counter()
    try:
        results = await asyncio.to_thread(semantic_search, user_id, question, top_k, document_ids)
    except AppError:
        raise
    except RuntimeError as error:
        raise AppError(503, "retrieval_unavailable", str(error)) from error
    if not results:
        return RAGQueryResponse(question=question, answer="I could not find supporting evidence in the selected documents.", confidence="unknown", citations=[], retrieved_count=0)

    chunk_ids = [result.chunk_id for result in results]
    rows = await session.scalars(select(DocumentChunk).where(DocumentChunk.id.in_(chunk_ids), DocumentChunk.user_id == user_id))
    chunks = {row.id: row for row in rows}
    evidence = evidence_from_results(results, chunks)
    if not evidence:
        return RAGQueryResponse(question=question, answer="I could not verify the retrieved evidence.", confidence="unknown", citations=[], retrieved_count=0)

    try:
        llm_result = await asyncio.to_thread(get_llm_provider().generate_grounded_answer, question, evidence)
    except RuntimeError as error:
        raise AppError(503, "llm_unavailable", str(error)) from error
    citations = validate_citations(llm_result, chunks)
    if not citations:
        answer_text = "I could not verify a supporting source for this answer."
        confidence = "unknown"
    else:
        answer_text = llm_result.answer.answer
        confidence = llm_result.answer.confidence
    usage = AIUsage(user_id=user_id, provider="gemini", model=llm_result.model, input_tokens=llm_result.input_tokens, output_tokens=llm_result.output_tokens, request_duration_ms=int((perf_counter() - started) * 1000))
    session.add(usage)
    await session.commit()
    names = {result.chunk_id: result.document_name for result in results}
    for citation in citations:
        citation.document_name = names.get(citation.chunk_id, "Unknown document")
    return RAGQueryResponse(question=question, answer=answer_text, confidence=confidence, citations=citations, retrieved_count=len(evidence), model=llm_result.model)
