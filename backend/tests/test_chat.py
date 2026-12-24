import asyncio
from collections.abc import AsyncGenerator, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db_session
from app.main import app
from app.models import entities  # noqa: F401

TRUSTED_ORIGIN = "http://localhost:5173"


@pytest.fixture
def chat_client() -> Generator[TestClient, None, None]:
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def prepare() -> None:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    asyncio.run(prepare())

    async def override_session() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def register(client: TestClient, email: str) -> str:
    response = client.post("/api/v1/auth/register", json={"name": "Chat User", "email": email, "password": "secure-password"}, headers={"Origin": TRUSTED_ORIGIN})
    return response.json()["access_token"]


def test_conversations_are_isolated_between_users(chat_client: TestClient) -> None:
    first_token = register(chat_client, "chat-first@example.com")
    first_headers = {"Authorization": f"Bearer {first_token}"}
    created = chat_client.post("/api/v1/chat/conversations", headers=first_headers, json={"title": "Annual report questions"})
    assert created.status_code == 201
    conversation_id = created.json()["id"]

    assert chat_client.get("/api/v1/chat/conversations", headers=first_headers).json()[0]["id"] == conversation_id
    assert chat_client.get(f"/api/v1/chat/conversations/{conversation_id}", headers=first_headers).status_code == 200

    second_token = register(chat_client, "chat-second@example.com")
    second_headers = {"Authorization": f"Bearer {second_token}"}
    assert chat_client.get(f"/api/v1/chat/conversations/{conversation_id}", headers=second_headers).status_code == 404
    assert chat_client.delete(f"/api/v1/chat/conversations/{conversation_id}", headers=second_headers).status_code == 404
