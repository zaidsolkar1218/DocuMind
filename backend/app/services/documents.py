from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import AppError
from app.models import Collection, Document, ProcessingJob, User
from app.storage.local import LocalStorage
from app.vector_store.chroma import ChromaVectorStore


def validate_upload(filename: str | None, content: bytes) -> tuple[str, str]:
    settings = get_settings()
    original_name = Path(filename or "").name
    if not original_name or "." not in original_name:
        raise AppError(400, "invalid_file_type", "The uploaded file must have a supported extension.")
    extension = original_name.rsplit(".", 1)[1].lower()
    if extension not in settings.allowed_extensions:
        raise AppError(415, "unsupported_file_type", f"Files with .{extension} are not supported.")
    if not content:
        raise AppError(400, "empty_file", "The uploaded file is empty.")
    max_size = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_size:
        raise AppError(413, "file_too_large", f"Files must be smaller than {settings.max_upload_size_mb} MB.")
    if extension == "pdf" and not content.startswith(b"%PDF"):
        raise AppError(400, "invalid_file_signature", "The file does not appear to be a valid PDF.")
    if extension in {"jpg", "jpeg"} and not content.startswith(b"\xff\xd8\xff"):
        raise AppError(400, "invalid_file_signature", "The file does not appear to be a valid JPEG image.")
    if extension == "png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AppError(400, "invalid_file_signature", "The file does not appear to be a valid PNG image.")
    if extension in {"docx", "pptx", "xlsx"} and not content.startswith(b"PK"):
        raise AppError(400, "invalid_file_signature", "The file does not appear to be a valid Office document.")
    return original_name, extension


async def upload_document(session: AsyncSession, user: User, upload: UploadFile, collection_id: str | None) -> Document:
    content = await upload.read()
    original_name, extension = validate_upload(upload.filename, content)
    content_hash = sha256(content).hexdigest()
    duplicate = await session.scalar(select(Document).where(Document.user_id == user.id, Document.content_hash == content_hash))
    if duplicate:
        raise AppError(409, "duplicate_document", "This document is already in your library.", {"document_id": duplicate.id})
    if collection_id:
        collection = await session.scalar(select(Collection).where(Collection.id == collection_id, Collection.user_id == user.id))
        if not collection:
            raise AppError(404, "collection_not_found", "The selected collection was not found.")
    stored_filename = f"{uuid4().hex}.{extension}"
    storage = LocalStorage(get_settings().storage_directory)
    path = storage.save(user.id, stored_filename, content)
    document = Document(user_id=user.id, collection_id=collection_id, original_filename=original_name, stored_filename=stored_filename, content_hash=content_hash, file_type=extension, file_size=len(content), storage_path=str(path), processing_status="uploaded")
    session.add(document)
    await session.flush()
    session.add(ProcessingJob(document_id=document.id, job_type="ingestion", status="queued"))
    await session.commit()
    await session.refresh(document)
    return document


async def get_owned_document(session: AsyncSession, user: User, document_id: str) -> Document:
    document = await session.scalar(select(Document).where(Document.id == document_id, Document.user_id == user.id))
    if not document:
        raise AppError(404, "document_not_found", "The document was not found.")
    return document


async def delete_document(session: AsyncSession, user: User, document_id: str) -> None:
    document = await get_owned_document(session, user, document_id)
    LocalStorage(get_settings().storage_directory).delete(user.id, document.stored_filename)
    try:
        ChromaVectorStore().delete_document(document.id)
    except RuntimeError:
        pass
    await session.delete(document)
    await session.commit()


async def document_count(session: AsyncSession, user: User, query=None) -> int:
    statement = query if query is not None else select(Document)
    statement = statement.with_only_columns(func.count(Document.id)).where(Document.user_id == user.id)
    return int(await session.scalar(statement) or 0)

