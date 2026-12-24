from collections.abc import AsyncGenerator, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db_session
from app.main import app
from app.models import entities  # noqa: F401 - registers all models

TRUSTED_ORIGIN = "http://localhost:5173"


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def prepare() -> None:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    import asyncio

    asyncio.run(prepare())

    async def override_session() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def register(client: TestClient, email: str) -> str:
    response = client.post("/api/v1/auth/register", json={"name": "Library User", "email": email, "password": "secure-password"}, headers={"Origin": TRUSTED_ORIGIN})
    return response.json()["access_token"]


def test_upload_duplicate_and_user_isolation(client: TestClient) -> None:
    first_token = register(client, "first@example.com")
    headers = {"Authorization": f"Bearer {first_token}"}
    file_data = {"file": ("Report.pdf", b"%PDF-1.7\nDocuMind test", "application/pdf")}

    uploaded = client.post("/api/v1/documents/upload", headers=headers, files=file_data)
    assert uploaded.status_code == 201
    document = uploaded.json()
    assert document["original_filename"] == "Report.pdf"
    assert document["processing_status"] == "uploaded"

    listed = client.get("/api/v1/documents", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    duplicate = client.post("/api/v1/documents/upload", headers=headers, files=file_data)
    assert duplicate.status_code == 409

    second_token = register(client, "second@example.com")
    second_headers = {"Authorization": f"Bearer {second_token}"}
    assert client.get("/api/v1/documents", headers=second_headers).json()["total"] == 0
    assert client.get(f"/api/v1/documents/{document['id']}", headers=second_headers).status_code == 404


def test_document_filters_download_and_dashboard_are_user_scoped(client: TestClient) -> None:
    token = register(client, "analytics@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    first = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("Alpha.txt", b"NovaTech founded in 2018", "text/plain")},
    )
    second = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("Beta.txt", b"NovaDesk is the product", "text/plain")},
    )
    assert first.status_code == 201
    assert second.status_code == 201

    filtered = client.get("/api/v1/documents?q=Alpha&file_type=txt&sort=name_asc", headers=headers)
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["original_filename"] == "Alpha.txt"

    downloaded = client.get(f"/api/v1/documents/{first.json()['id']}/download", headers=headers)
    assert downloaded.status_code == 200
    assert downloaded.content == b"NovaTech founded in 2018"
    assert "Alpha.txt" in downloaded.headers["content-disposition"]

    dashboard = client.get("/api/v1/dashboard/summary", headers=headers)
    assert dashboard.status_code == 200
    summary = dashboard.json()
    assert summary["documents_total"] == 2
    assert summary["storage_used"] == len(b"NovaTech founded in 2018") + len(b"NovaDesk is the product")
    assert summary["file_type_counts"] == {"txt": 2}

    other_token = register(client, "analytics-other@example.com")
    other_headers = {"Authorization": f"Bearer {other_token}"}
    assert client.get(f"/api/v1/documents/{first.json()['id']}/download", headers=other_headers).status_code == 404
    assert client.get("/api/v1/dashboard/summary", headers=other_headers).json()["documents_total"] == 0


def test_upload_validation_rejects_empty_unsupported_and_corrupt_files(client: TestClient) -> None:
    token = register(client, "validation@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    assert client.post("/api/v1/documents/upload", headers=headers, files={"file": ("empty.txt", b"", "text/plain")}).status_code == 400
    assert client.post("/api/v1/documents/upload", headers=headers, files={"file": ("script.exe", b"MZ", "application/octet-stream")}).status_code == 415
    assert client.post("/api/v1/documents/upload", headers=headers, files={"file": ("broken.pdf", b"not-a-pdf", "application/pdf")}).status_code == 400
    assert client.post("/api/v1/documents/upload", headers=headers, files={"file": ("broken.docx", b"not-a-zip", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}).status_code == 400

