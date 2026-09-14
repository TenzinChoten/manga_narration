"""Shared pytest fixtures."""

import os
from collections.abc import AsyncGenerator, Generator
from pathlib import Path

import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

# [Reason] Settings load at import time; set test DB before any app imports.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/manga_narrator_test",
)

from app.db.session import async_session_factory, engine, get_db_session  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models.project import Project  # noqa: E402
from app.services.dependencies import get_storage_backend  # noqa: E402
from app.services.storage.local import LocalStorage  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def apply_migrations() -> Generator[None, None, None]:
    """Apply Alembic migrations to the test database once per test session."""
    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")
    yield


@pytest.fixture
def storage_root(tmp_path: Path) -> Path:
    """Provide an isolated storage directory for each test."""
    root = tmp_path / "storage"
    root.mkdir()
    return root


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async session that rolls back all changes after each test."""
    connection = await engine.connect()
    transaction = await connection.begin()
    # [Reason] Savepoints let route handlers commit without persisting test data.
    session = async_session_factory(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    )
    try:
        yield session
    finally:
        await session.close()
        await transaction.rollback()
        await connection.close()


@pytest_asyncio.fixture
async def client(
    db_session: AsyncSession,
    storage_root: Path,
) -> AsyncGenerator[TestClient, None]:
    """TestClient with DB and storage dependencies overridden."""
    app = create_app()
    storage = LocalStorage(storage_root)

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    def override_storage() -> LocalStorage:
        return storage

    app.dependency_overrides[get_db_session] = override_get_db
    app.dependency_overrides[get_storage_backend] = override_storage
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def project(db_session: AsyncSession) -> Project:
    """Create a project for ingestion tests."""
    project = Project(name="Test Project", description="Ingestion tests")
    db_session.add(project)
    await db_session.flush()
    return project
