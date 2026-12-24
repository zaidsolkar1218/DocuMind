import logging
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from sqlalchemy import select

from app.database.session import SessionLocal
from app.document_processing import extract_file
from app.models import Document, DocumentUnit, ProcessingJob
from app.services.indexing import index_document_by_id

logger = logging.getLogger(__name__)


async def process_document_by_id(document_id: str) -> None:
    """Run ingestion as a background task without leaking task exceptions to clients."""
    try:
        await _process_document_by_id(document_id)
    except Exception:
        logger.exception("Document processing task failed", extra={"document_id": document_id})


async def _process_document_by_id(document_id: str) -> None:
    async with SessionLocal() as session:
        document = await session.get(Document, document_id)
        if not document:
            return
        job = await session.scalar(select(ProcessingJob).where(ProcessingJob.document_id == document.id, ProcessingJob.job_type == "ingestion").order_by(ProcessingJob.created_at.desc()))
        started = perf_counter()
        document.processing_status = "processing"
        if job:
            job.status = "processing"
            job.started_at = datetime.now(UTC)
        await session.commit()
        try:
            extracted = extract_file(Path(document.storage_path), document.file_type)
            for unit in await session.scalars(select(DocumentUnit).where(DocumentUnit.document_id == document.id)):
                await session.delete(unit)
            await session.flush()
            for unit in extracted.units:
                session.add(DocumentUnit(document_id=document.id, unit_type=unit.unit_type, unit_number=unit.unit_number, title=unit.title, extracted_text=unit.text, extraction_status="completed" if unit.text else "warning", unit_metadata=unit.metadata))
            document.unit_count = len(extracted.units)
            document.page_count = sum(1 for unit in extracted.units if unit.unit_type == "page") or None
            document.extracted_text_size = sum(len(unit.text) for unit in extracted.units)
            document.processing_warnings = extracted.warnings + [warning for unit in extracted.units for warning in unit.warnings]
            document.processing_duration_ms = int((perf_counter() - started) * 1000)
            extraction_succeeded = bool(extracted.units and not all(not unit.text for unit in extracted.units))
            # Keep the document in processing until its chunks and vectors are ready.
            # The browser uses this state to decide when semantic search is safe.
            document.processing_status = "processing" if extraction_succeeded else "failed"
            if job:
                job.status = "processing" if extraction_succeeded else "failed"
                job.error_message = "\n".join(document.processing_warnings) or None
                job.completed_at = None if extraction_succeeded else datetime.now(UTC)
            await session.commit()
            if extraction_succeeded:
                try:
                    await index_document_by_id(document.id)
                    document.processing_status = "completed"
                    if job:
                        job.status = "completed"
                        job.completed_at = datetime.now(UTC)
                    await session.commit()
                except Exception as error:
                    document.processing_status = "completed"
                    document.processing_warnings = (document.processing_warnings or []) + [f"Embedding index unavailable: {error.__class__.__name__}."]
                    if job:
                        job.status = "completed"
                        job.error_message = "\n".join(document.processing_warnings)
                        job.completed_at = datetime.now(UTC)
                    await session.commit()
        except Exception as error:
            document.processing_status = "failed"
            document.processing_warnings = [f"Processing failed: {error.__class__.__name__}."]
            if job:
                job.status = "failed"
                job.error_message = str(error)
                job.completed_at = datetime.now(UTC)
            await session.commit()

