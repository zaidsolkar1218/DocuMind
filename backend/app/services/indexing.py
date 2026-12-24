from datetime import UTC, datetime

from sqlalchemy import select

from app.database.session import SessionLocal
from app.embeddings.provider import get_embedding_provider
from app.models import Document, DocumentChunk, DocumentUnit, ProcessingJob
from app.models.entities import new_id
from app.rag.chunking import chunk_text
from app.vector_store.chroma import ChromaVectorStore


async def index_document_by_id(document_id: str) -> None:
    async with SessionLocal() as session:
        document = await session.get(Document, document_id)
        if not document:
            return
        units = list(await session.scalars(select(DocumentUnit).where(DocumentUnit.document_id == document_id).order_by(DocumentUnit.unit_number)))
        chunks = []
        for unit in units:
            for chunk in chunk_text(unit.extracted_text):
                chunks.append((unit, chunk))
        provider = get_embedding_provider()
        vectors = provider.embed([chunk.text for _, chunk in chunks])
        if len(vectors) != len(chunks):
            raise RuntimeError("Embedding provider returned an unexpected number of vectors.")
        await session.execute(DocumentChunk.__table__.delete().where(DocumentChunk.document_id == document_id))
        vector_store = ChromaVectorStore()
        vector_store.delete_document(document_id)
        rows = []
        ids = []
        metadatas = []
        texts = []
        for document_chunk_index, ((unit, chunk), vector) in enumerate(zip(chunks, vectors, strict=True)):
            chunk_id = new_id()
            row = DocumentChunk(id=chunk_id, document_id=document.id, user_id=document.user_id, unit_id=unit.id, chunk_index=document_chunk_index, chunk_text=chunk.text, page_number=unit.unit_metadata.get("page_number"), section_title=unit.title, source_start=chunk.start, source_end=chunk.end, embedding_model=provider.model_name, embedding_dimension=len(vector))
            rows.append(row)
            ids.append(chunk_id)
            texts.append(chunk.text)
            metadatas.append({"user_id": document.user_id, "document_id": document.id, "document_name": document.original_filename, "chunk_id": chunk_id, "unit_type": unit.unit_type, "unit_number": unit.unit_number, "page_number": unit.unit_metadata.get("page_number") or 0, "section_title": unit.title or ""})
        session.add_all(rows)
        await session.commit()
        vector_store.upsert(ids=ids, embeddings=vectors, documents=texts, metadatas=metadatas)
        job = await session.scalar(select(ProcessingJob).where(ProcessingJob.document_id == document.id, ProcessingJob.job_type == "embedding").order_by(ProcessingJob.created_at.desc()))
        if not job:
            job = ProcessingJob(document_id=document.id, job_type="embedding")
            session.add(job)
        job.status = "completed"
        job.started_at = job.started_at or datetime.now(UTC)
        job.completed_at = datetime.now(UTC)
        await session.commit()

