from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database.session import get_db_session
from app.models import User
from app.schemas.intelligence import ExportRequest, ExportResponse
from app.services.exports import create_export, export_response, get_owned_export

router = APIRouter(prefix="/exports", tags=["exports"])


@router.post("/create", response_model=ExportResponse)
async def create(payload: ExportRequest, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> ExportResponse:
    return export_response(await create_export(session, user, payload))


@router.get("/{export_id}", response_model=ExportResponse)
async def get_export(export_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> ExportResponse:
    return export_response(await get_owned_export(session, user, export_id))


@router.get("/{export_id}/download")
async def download(export_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> FileResponse:
    export = await get_owned_export(session, user, export_id)
    if export.status != "completed" or not export.storage_path:
        from app.core.errors import AppError

        raise AppError(409, "export_not_ready", "The export is not ready for download.")
    path = Path(export.storage_path).resolve()
    if not path.is_file():
        from app.core.errors import AppError

        raise AppError(404, "export_file_missing", "The export file is no longer available.")
    return FileResponse(path, filename=path.name)
