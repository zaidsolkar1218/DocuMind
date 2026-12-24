from collections.abc import AsyncGenerator, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.csrf import _normalize_origin
from app.database.base import Base
from app.database.session import get_db_session
from app.main import app
from app.models import entities  # noqa: F401 - registers all models

TRUSTED_ORIGIN = "http://localhost:5173"
AUTH_PAYLOAD = {
    "name": "Origin User",
    "email": "origin@example.com",
    "password": "secure-password",
}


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


def origin_headers(origin: str | None) -> dict[str, str]:
    return {"Origin": origin} if origin is not None else {}


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("http://localhost:5173", "HTTP://LOCALHOST:5173"),
        ("http://localhost", "http://localhost:80"),
        ("https://localhost", "https://localhost:443"),
    ],
)
def test_equivalent_origins_normalize_identically(first: str, second: str) -> None:
    assert _normalize_origin(first) == _normalize_origin(second)


def test_non_default_ports_and_schemes_remain_distinct() -> None:
    assert _normalize_origin("http://localhost:5173") != _normalize_origin(
        "http://localhost:5174"
    )
    assert _normalize_origin("http://localhost:5173") != _normalize_origin(
        "https://localhost:5173"
    )


def test_all_auth_endpoints_require_the_trusted_origin(client: TestClient) -> None:
    register = client.post(
        "/api/v1/auth/register",
        json=AUTH_PAYLOAD,
        headers=origin_headers(TRUSTED_ORIGIN),
    )
    assert register.status_code == 201

    for endpoint in ("register", "login", "refresh", "logout"):
        payload = AUTH_PAYLOAD if endpoint in {"register", "login"} else None
        response = client.post(
            f"/api/v1/auth/{endpoint}",
            json=payload,
            headers=origin_headers("https://evil.example"),
        )
        assert response.status_code == 403


@pytest.mark.parametrize("endpoint", ["register", "login", "refresh", "logout"])
def test_auth_endpoints_reject_missing_origin(
    client: TestClient,
    endpoint: str,
) -> None:
    payload = AUTH_PAYLOAD if endpoint in {"register", "login"} else None
    response = client.post(f"/api/v1/auth/{endpoint}", json=payload)
    assert response.status_code == 403


@pytest.mark.parametrize(
    "origin",
    [
        "http://localhost:5174",
        "https://localhost:5173",
        "http://localhost:5173/path",
        "http://localhost:5173?query=1",
        "http://localhost:5173#fragment",
        "http://user:pass@localhost:5173",
        "ftp://localhost:5173",
        "not-an-origin",
        "http://localhost:not-a-port",
    ],
)
@pytest.mark.parametrize("endpoint", ["register", "login", "refresh", "logout"])
def test_auth_endpoints_reject_invalid_origins(
    client: TestClient,
    endpoint: str,
    origin: str,
) -> None:
    payload = AUTH_PAYLOAD if endpoint in {"register", "login"} else None
    response = client.post(
        f"/api/v1/auth/{endpoint}",
        json=payload,
        headers=origin_headers(origin),
    )
    assert response.status_code == 403
