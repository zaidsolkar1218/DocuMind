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
ORIGIN_HEADERS = {"Origin": TRUSTED_ORIGIN}


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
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


def test_register_login_me_refresh_and_logout(client: TestClient) -> None:
    register = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Ada Lovelace",
            "email": "ADA@example.com",
            "password": "secure-password",
        },
        headers=ORIGIN_HEADERS,
    )
    assert register.status_code == 201

    body = register.json()
    assert body["user"]["email"] == "ada@example.com"
    assert body["token_type"] == "bearer"

    access_token = body["access_token"]

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me.status_code == 200
    assert me.json()["name"] == "Ada Lovelace"

    duplicate = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Another Ada",
            "email": "ada@example.com",
            "password": "secure-password",
        },
        headers=ORIGIN_HEADERS,
    )
    assert duplicate.status_code == 409

    logout = client.post("/api/v1/auth/logout", headers=ORIGIN_HEADERS)
    assert logout.status_code == 204

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "ada@example.com",
            "password": "secure-password",
        },
        headers=ORIGIN_HEADERS,
    )
    assert login.status_code == 200
    assert login.json()["user"]["id"] == body["user"]["id"]

    refresh = client.post("/api/v1/auth/refresh", headers=ORIGIN_HEADERS)
    assert refresh.status_code == 200
    assert refresh.json()["access_token"]


def test_invalid_credentials_are_rejected(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Grace Hopper",
            "email": "grace@example.com",
            "password": "secure-password",
        },
        headers=ORIGIN_HEADERS,
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "grace@example.com",
            "password": "wrong-password",
        },
        headers=ORIGIN_HEADERS,
    )

    assert response.status_code == 401


def test_refresh_token_cannot_be_reused_after_rotation(
    client: TestClient,
) -> None:
    register = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Ada Lovelace",
            "email": "replay@example.com",
            "password": "secure-password",
        },
        headers=ORIGIN_HEADERS,
    )
    assert register.status_code == 201

    old_refresh_token = client.cookies.get("documind_refresh")
    assert old_refresh_token

    first_refresh = client.post("/api/v1/auth/refresh", headers=ORIGIN_HEADERS)
    assert first_refresh.status_code == 200

    new_refresh_token = client.cookies.get("documind_refresh")
    assert new_refresh_token
    assert new_refresh_token != old_refresh_token

    # Simulate replay using only the previously rotated refresh token.
    client.cookies.clear()
    client.cookies.set("documind_refresh", old_refresh_token)
    replay = client.post("/api/v1/auth/refresh", headers=ORIGIN_HEADERS)

    assert replay.status_code == 401
