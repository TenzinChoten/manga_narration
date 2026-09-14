"""Chapter ingestion orchestration."""

import asyncio
import logging
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config.settings import Settings
from app.models.chapter import Chapter
from app.models.page import Page
from app.models.project import Project
from app.services.ingestion.exceptions import (
    IngestionConflictError,
    IngestionValidationError,
    ProjectNotFoundError,
)
from app.services.ingestion.image_validation import ImageMetadata, validate_image
from app.services.ingestion.page_ordering import OrderedUpload, order_uploads
from app.services.storage.base import StorageBackend

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ValidatedPage:
    """A page ready for persistence."""

    page_number: int
    content: bytes
    metadata: ImageMetadata


class ChapterIngestionService:
    """Import chapter page images into storage and the database."""

    def __init__(
        self,
        session: AsyncSession,
        storage: StorageBackend,
        settings: Settings,
    ) -> None:
        self.session = session
        self.storage = storage
        self.settings = settings

    async def ingest_chapter(
        self,
        project_id: int,
        chapter_number: int,
        title: str | None,
        summary: str | None,
        uploads: list[tuple[str, bytes]],
    ) -> Chapter:
        """Validate, store, and persist a chapter import atomically."""
        logger.info(
            "Starting chapter import (project_id=%s, chapter_number=%s, files=%s)",
            project_id,
            chapter_number,
            len(uploads),
        )

        await self._ensure_project_exists(project_id)
        await self._ensure_chapter_number_available(project_id, chapter_number)

        ordered_uploads = order_uploads(uploads)
        validated_pages = self._validate_pages(ordered_uploads)

        saved_paths: list[str] = []
        chapter_directory: str | None = None

        try:
            chapter = Chapter(
                project_id=project_id,
                chapter_number=chapter_number,
                title=title,
                summary=summary,
            )
            self.session.add(chapter)
            await self.session.flush()

            chapter_directory = f"projects/{project_id}/chapters/{chapter.id}"

            for page_data in validated_pages:
                relative_path = (
                    f"{chapter_directory}/pages/"
                    f"{page_data.page_number:03d}.{page_data.metadata.extension}"
                )
                # [Reason] File I/O runs in a thread to avoid blocking the event loop.
                await asyncio.to_thread(
                    self.storage.save_file,
                    relative_path,
                    page_data.content,
                )
                saved_paths.append(relative_path)

                self.session.add(
                    Page(
                        chapter_id=chapter.id,
                        page_number=page_data.page_number,
                        image_path=relative_path,
                        width=page_data.metadata.width,
                        height=page_data.metadata.height,
                    )
                )

            await self.session.commit()

            result = await self.session.execute(
                select(Chapter)
                .options(selectinload(Chapter.pages))
                .where(Chapter.id == chapter.id)
            )
            chapter = result.scalar_one()

            logger.info(
                "Chapter import completed (project_id=%s, chapter_id=%s, pages=%s)",
                project_id,
                chapter.id,
                len(validated_pages),
            )
            return chapter
        except Exception:
            logger.exception(
                "Chapter import failed (project_id=%s, chapter_number=%s)",
                project_id,
                chapter_number,
            )
            await self.session.rollback()
            await self._cleanup_saved_files(saved_paths, chapter_directory)
            raise

    async def _ensure_project_exists(self, project_id: int) -> None:
        project = await self.session.get(Project, project_id)
        if project is None:
            raise ProjectNotFoundError(f"Project {project_id} not found")

    async def _ensure_chapter_number_available(
        self,
        project_id: int,
        chapter_number: int,
    ) -> None:
        result = await self.session.execute(
            select(Chapter.id).where(
                Chapter.project_id == project_id,
                Chapter.chapter_number == chapter_number,
            )
        )
        if result.scalar_one_or_none() is not None:
            raise IngestionConflictError(
                f"Chapter {chapter_number} already exists for project {project_id}"
            )

    def _validate_pages(self, ordered_uploads: list[OrderedUpload]) -> list[ValidatedPage]:
        validated: list[ValidatedPage] = []
        max_size_bytes = self.settings.max_page_size_bytes

        for upload in ordered_uploads:
            metadata = validate_image(upload.content, max_size_bytes)
            validated.append(
                ValidatedPage(
                    page_number=upload.page_number,
                    content=upload.content,
                    metadata=metadata,
                )
            )

        return validated

    async def _cleanup_saved_files(
        self,
        saved_paths: list[str],
        chapter_directory: str | None,
    ) -> None:
        """Remove filesystem artifacts created before a failed import."""
        if chapter_directory is not None:
            await asyncio.to_thread(self.storage.delete_directory, chapter_directory)
            return

        for relative_path in saved_paths:
            await asyncio.to_thread(self.storage.delete_file, relative_path)
