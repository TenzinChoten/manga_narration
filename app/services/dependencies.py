"""FastAPI dependencies for service layer."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.db.session import get_db_session
from app.services.ingestion.chapter_ingestion import ChapterIngestionService
from app.services.storage.base import StorageBackend
from app.services.storage.local import LocalStorage


def get_storage_backend() -> StorageBackend:
    """Return the configured storage backend for the current request."""
    return LocalStorage(settings.storage_root_path)


def get_chapter_ingestion_service(
    session: AsyncSession = Depends(get_db_session),
    storage: StorageBackend = Depends(get_storage_backend),
) -> ChapterIngestionService:
    """Build a chapter ingestion service for the current request."""
    return ChapterIngestionService(session=session, storage=storage, settings=settings)
