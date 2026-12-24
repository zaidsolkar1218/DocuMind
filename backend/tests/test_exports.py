import csv
import json
from types import SimpleNamespace

import pandas as pd
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.errors import AppError
from app.database.base import Base
from app.models.entities import (
    Document,
    ExportJob,
    ExtractedInformation,
    User,
)
from app.schemas.intelligence import ExportRequest
from app.services import exports


async def create_test_context(storage_directory, monkeypatch):
    monkeypatch.setattr(
        exports,
        "get_settings",
        lambda: SimpleNamespace(storage_directory=str(storage_directory)),
    )

    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
    )

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )
    session = session_factory()

    user = User(
        name="Export Test User",
        email="export-test@example.com",
        password_hash="hashed-password",
    )
    other_user = User(
        name="Other User",
        email="other-export-test@example.com",
        password_hash="hashed-password",
    )

    session.add_all([user, other_user])
    await session.flush()

    document = Document(
        user_id=user.id,
        original_filename="sample.pdf",
        stored_filename="sample-test.pdf",
        content_hash="a" * 64,
        file_type="application/pdf",
        file_size=1024,
        storage_path="/tmp/sample.pdf",
    )
    session.add(document)
    await session.flush()

    extraction = ExtractedInformation(
        user_id=user.id,
        document_id=document.id,
        extraction_type="test",
        structured_data={
            "values": {
                "name": "Ada Lovelace",
                "score": 98,
                "active": True,
            }
        },
    )
    session.add(extraction)
    await session.commit()

    return engine, session, user, other_user, extraction


@pytest.mark.asyncio
@pytest.mark.parametrize("file_format", ["json", "csv", "xlsx"])
async def test_create_export_generates_supported_formats(
    tmp_path,
    monkeypatch,
    file_format,
):
    engine, session, user, _, extraction = await create_test_context(
        tmp_path,
        monkeypatch,
    )

    try:
        result = await exports.create_export(
            session,
            user,
            ExportRequest(
                source_type="extraction",
                source_id=extraction.id,
                format=file_format,
            ),
        )

        assert result.status == "completed"
        assert result.storage_path is not None

        path = __import__("pathlib").Path(result.storage_path)
        assert path.exists()
        assert path.suffix == f".{file_format}"
        assert path.parent == tmp_path.resolve() / "exports" / user.id

        if file_format == "json":
            data = json.loads(path.read_text(encoding="utf-8"))
            assert data == {
                "name": "Ada Lovelace",
                "score": 98,
                "active": True,
            }

        elif file_format == "csv":
            with path.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.reader(stream))

            assert rows[0] == ["field", "value"]
            assert rows[1:] == [
                ["name", "Ada Lovelace"],
                ["score", "98"],
                ["active", "True"],
            ]

        else:
            data = pd.read_excel(path)
            assert data.iloc[0]["name"] == "Ada Lovelace"
            assert data.iloc[0]["score"] == 98
            assert bool(data.iloc[0]["active"]) is True

    finally:
        await session.close()
        await engine.dispose()


@pytest.mark.asyncio
async def test_create_export_rejects_another_users_extraction(
    tmp_path,
    monkeypatch,
):
    engine, session, _, other_user, extraction = await create_test_context(
        tmp_path,
        monkeypatch,
    )

    try:
        with pytest.raises(AppError):
            await exports.create_export(
                session,
                other_user,
                ExportRequest(
                    source_type="extraction",
                    source_id=extraction.id,
                    format="json",
                ),
            )
    finally:
        await session.close()
        await engine.dispose()


@pytest.mark.asyncio
async def test_create_export_rejects_unsupported_format(
    tmp_path,
    monkeypatch,
):
    engine, session, user, _, extraction = await create_test_context(
        tmp_path,
        monkeypatch,
    )

    try:
        invalid_request = ExportRequest.model_construct(
            source_type="extraction",
            source_id=extraction.id,
            format="xml",
        )

        with pytest.raises(AppError):
            await exports.create_export(
                session,
                user,
                invalid_request,
            )
    finally:
        await session.close()
        await engine.dispose()


@pytest.mark.asyncio
async def test_create_export_records_generation_failure(
    tmp_path,
    monkeypatch,
):
    invalid_storage = tmp_path / "not-a-directory"
    invalid_storage.write_text("blocking directory creation")

    engine, session, user, _, extraction = await create_test_context(
        invalid_storage,
        monkeypatch,
    )

    try:
        result = await exports.create_export(
            session,
            user,
            ExportRequest(
                source_type="extraction",
                source_id=extraction.id,
                format="json",
            ),
        )

        assert result.status == "failed"
        assert result.storage_path is None
        assert result.error_message is not None

    finally:
        await session.close()
        await engine.dispose()


@pytest.mark.asyncio
async def test_get_owned_export_rejects_another_user(
    tmp_path,
    monkeypatch,
):
    engine, session, user, other_user, extraction = await create_test_context(
        tmp_path,
        monkeypatch,
    )

    try:
        export = await exports.create_export(
            session,
            user,
            ExportRequest(
                source_type="extraction",
                source_id=extraction.id,
                format="json",
            ),
        )

        with pytest.raises(AppError):
            await exports.get_owned_export(
                session,
                other_user,
                export.id,
            )

    finally:
        await session.close()
        await engine.dispose()


@pytest.mark.asyncio
async def test_export_response_includes_download_url_when_completed():
    export = ExportJob(
        id="export-test-id",
        user_id="user-test-id",
        export_type="extraction_json",
        status="completed",
    )

    response = exports.export_response(export)

    assert response.id == "export-test-id"
    assert response.source_type == "extraction"
    assert response.format == "json"
    assert response.status == "completed"
    assert response.download_url == (
        "/api/v1/exports/export-test-id/download"
    )


@pytest.mark.asyncio
async def test_export_response_hides_download_url_when_failed():
    export = ExportJob(
        id="failed-export-id",
        user_id="user-test-id",
        export_type="extraction_csv",
        status="failed",
    )

    response = exports.export_response(export)

    assert response.status == "failed"
    assert response.download_url is None
