"""FastAPI dependencies for service layer."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.db.session import get_db_session
from app.services.ingestion.chapter_ingestion import ChapterIngestionService
from app.services.providers import registry
from app.services.providers.narration.base import NarrationProvider
from app.services.providers.ocr.base import OCRProvider
from app.services.providers.tts.base import TTSProvider
from app.services.providers.video.base import VideoRenderer
from app.services.providers.vision.base import VisionProvider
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


# ---------------------------------------------------------------------------
# AI provider dependencies (Step 4.1+)
# ---------------------------------------------------------------------------


def get_ocr_provider() -> OCRProvider:
    """Return the configured OCR provider."""
    return registry.get_ocr_provider(settings.ocr_provider)


def get_vision_provider() -> VisionProvider:
    """Return the configured vision analysis provider."""
    return registry.get_vision_provider(settings.vision_provider)


def get_narration_provider() -> NarrationProvider:
    """Return the configured narration generation provider."""
    return registry.get_narration_provider(settings.narration_provider)


def get_tts_provider() -> TTSProvider:
    """Return the configured TTS provider."""
    return registry.get_tts_provider(settings.tts_provider)


def get_video_renderer() -> VideoRenderer:
    """Return the configured video renderer."""
    return registry.get_video_renderer(settings.video_renderer)
