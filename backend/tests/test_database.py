import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.models import User


@pytest.mark.asyncio
async def test_metadata_creates_schema_and_user() -> None:
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        user = User(name="Test User", email="test@example.com", password_hash="hashed")
        session.add(user)
        await session.commit()
        result = await session.scalar(select(User).where(User.email == "test@example.com"))

    assert result is not None
    assert result.name == "Test User"
    await engine.dispose()

