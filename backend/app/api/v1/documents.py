from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import asc, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.database.session import get_db_session
from app.models import Document, User
from app.schemas.documents import DocumentListResponse, DocumentResponse
from app.services.documents import (
    delete_document,
    document_count,
    get_owned_document,
    upload_document,
)
from app.services.processing import process_document_by_id
from app.storage.local import LocalStorage

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    collection_id: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> Document:
    document = await upload_document(session, user, file, collection_id)
    if background_tasks is not None:
        background_tasks.add_task(process_document_by_id, document.id)
    return document


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status_filter: str | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None, min_length=1, max_length=160),
    file_type: str | None = Query(default=None, min_length=1, max_length=20),
    sort: str = Query(default="date_desc", pattern="^(date_desc|date_asc|name_asc|name_desc)$"),
    collection_id: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> DocumentListResponse:
    query = select(Document).where(Document.user_id == user.id)
    if status_filter:
        query = query.where(Document.processing_status == status_filter)
    if collection_id:
        query = query.where(Document.collection_id == collection_id)
    if q:
        query = query.where(Document.original_filename.ilike(f"%{q.strip()}%"))
    if file_type:
        query = query.where(Document.file_type == file_type.lower().lstrip("."))
    ordering = {
        "date_desc": desc(Document.created_at),
        "date_asc": asc(Document.created_at),
        "name_asc": asc(Document.original_filename),
        "name_desc": desc(Document.original_filename),
    }[sort]
    result = await session.scalars(query.order_by(ordering).offset(offset).limit(limit))
    return DocumentListResponse(items=list(result), total=await document_count(session, user, query), limit=limit, offset=offset)


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> Document:
    return await get_owned_document(session, user, document_id)


@router.get("/{document_id}/status", response_model=DocumentResponse)
async def document_status(document_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> Document:
    return await get_owned_document(session, user, document_id)


@router.post("/{document_id}/process", response_model=DocumentResponse, status_code=status.HTTP_202_ACCEPTED)
async def process_document(document_id: str, background_tasks: BackgroundTasks, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> Document:
    document = await get_owned_document(session, user, document_id)
    background_tasks.add_task(process_document_by_id, document.id)
    return document


@router.patch("/{document_id}", response_model=DocumentResponse)
async def rename_document(document_id: str, filename: str = Query(min_length=1, max_length=255), user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> Document:
    document = await get_owned_document(session, user, document_id)
    safe_name = filename.strip()
    if not safe_name:
        raise AppError(400, "invalid_filename", "A document name is required.")
    document.original_filename = safe_name
    await session.commit()
    await session.refresh(document)
    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_document(document_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> None:
    await delete_document(session, user, document_id)


@router.get("/{document_id}/download")
async def download_document(document_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)):
    document = await get_owned_document(session, user, document_id)
    path = get_settings().storage_directory
    file_path = LocalStorage(path).document_path(user.id, document.stored_filename)
    if not file_path.is_file():
        raise AppError(404, "document_file_not_found", "The document file is no longer available.")
    media_types = {"pdf": "application/pdf", "txt": "text/plain", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
    return FileResponse(file_path, filename=document.original_filename, media_type=media_types.get(document.file_type, "application/octet-stream"))

