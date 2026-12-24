import csv
import json
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import AppError
from app.models import ExportJob, ExtractedInformation, User
from app.schemas.intelligence import ExportRequest, ExportResponse


async def create_export(
    session: AsyncSession,
    user: User,
    request: ExportRequest,
) -> ExportJob:
    extraction = await session.scalar(
        select(ExtractedInformation).where(
            ExtractedInformation.id == request.source_id,
            ExtractedInformation.user_id == user.id,
        )
    )

    if not extraction:
        raise AppError(
            404,
            "extraction_not_found",
            "The extraction result was not found.",
        )

    if request.format not in {"json", "csv", "xlsx"}:
        raise AppError(
            400,
            "unsupported_export_format",
            "The requested export format is not supported.",
        )

    export = ExportJob(
        user_id=user.id,
        export_type=f"{request.source_type}_{request.format}",
        status="processing",
    )
    session.add(export)
    await session.flush()

    try:
        root = (
            Path(get_settings().storage_directory).resolve()
            / "exports"
            / user.id
        )
        root.mkdir(parents=True, exist_ok=True)

        values = extraction.structured_data.get(
            "values",
            extraction.structured_data,
        )

        if request.format == "json":
            path = root / f"{uuid4().hex}.json"
            path.write_text(
                json.dumps(values, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )

        elif request.format == "csv":
            path = root / f"{uuid4().hex}.csv"
            with path.open(
                "w",
                newline="",
                encoding="utf-8",
            ) as stream:
                writer = csv.writer(stream)
                writer.writerow(["field", "value"])
                writer.writerows(
                    (
                        key,
                        value
                        if isinstance(value, (str, int, float, bool))
                        else json.dumps(value, ensure_ascii=False),
                    )
                    for key, value in values.items()
                )

        else:
            path = root / f"{uuid4().hex}.xlsx"

            import pandas as pd

            pd.DataFrame([values]).to_excel(path, index=False)

        export.storage_path = str(path)
        export.status = "completed"

    except Exception as error:
        export.status = "failed"
        export.error_message = str(error)

    await session.commit()
    await session.refresh(export)

    return export


def export_response(export: ExportJob) -> ExportResponse:
    source_type, _, file_format = export.export_type.partition("_")

    return ExportResponse(
        id=export.id,
        source_type=source_type,
        format=file_format,
        status=export.status,
        download_url=(
            f"/api/v1/exports/{export.id}/download"
            if export.status == "completed"
            else None
        ),
    )


async def get_owned_export(
    session: AsyncSession,
    user: User,
    export_id: str,
) -> ExportJob:
    export = await session.scalar(
        select(ExportJob).where(
            ExportJob.id == export_id,
            ExportJob.user_id == user.id,
        )
    )

    if not export:
        raise AppError(
            404,
            "export_not_found",
            "The export was not found.",
        )

    return export
