"""Page delete and reorder operations."""

import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.chapter import Chapter
from app.models.page import Page
from app.services.storage.base import StorageBackend

logger = logging.getLogger(__name__)


class PageManagementError(Exception):
    """Base error for page management operations."""


class PageNotFoundError(PageManagementError):
    """Raised when a page cannot be found in the requested chapter."""


class InvalidPageOrderError(PageManagementError):
    """Raised when a reorder request is invalid."""


async def _get_chapter_with_pages(
    session: AsyncSession,
    project_id: int,
    chapter_id: int,
) -> Chapter:
    result = await session.execute(
        select(Chapter)
        .options(selectinload(Chapter.pages))
        .where(
            Chapter.id == chapter_id,
            Chapter.project_id == project_id,
        )
    )
    chapter = result.scalar_one_or_none()
    if chapter is None:
        raise PageNotFoundError(f"Chapter {chapter_id} not found")
    return chapter


async def _reload_chapter_with_pages(
    session: AsyncSession,
    chapter_id: int,
) -> Chapter:
    """Return a chapter with pages loaded from the database."""
    # [Reason] Delete/reorder can leave stale rows in the in-memory pages collection.
    existing = await session.get(Chapter, chapter_id)
    if existing is not None:
        session.expire(existing, ["pages"])

    result = await session.execute(
        select(Chapter)
        .options(selectinload(Chapter.pages))
        .where(Chapter.id == chapter_id)
        .execution_options(populate_existing=True)
    )
    return result.scalar_one()


async def _renumber_pages(session: AsyncSession, pages: list[Page]) -> None:
    """Assign sequential page numbers 1..n without unique constraint conflicts."""
    ordered = sorted(pages, key=lambda page: page.page_number)
    for index, page in enumerate(ordered, start=1):
        page.page_number = -index
    await session.flush()

    for index, page in enumerate(ordered, start=1):
        page.page_number = index


async def delete_page(
    session: AsyncSession,
    storage: StorageBackend,
    project_id: int,
    chapter_id: int,
    page_id: int,
) -> tuple[Chapter, list[str]]:
    """Delete a page, remove its file, and renumber remaining pages."""
    chapter = await _get_chapter_with_pages(session, project_id, chapter_id)
    page = next((item for item in chapter.pages if item.id == page_id), None)
    if page is None:
        raise PageNotFoundError(f"Page {page_id} not found")

    image_path = page.image_path
    await session.delete(page)
    # [Reason] Keep the loaded relationship aligned with the deleted row before renumbering.
    if page in chapter.pages:
        chapter.pages.remove(page)
    await session.flush()

    result = await session.execute(select(Page).where(Page.chapter_id == chapter_id))
    remaining = list(result.scalars().all())
    if remaining:
        await _renumber_pages(session, remaining)

    await session.commit()

    warnings: list[str] = []
    try:
        await asyncio.to_thread(storage.delete_file, image_path)
    except Exception:
        logger.exception(
            "Failed to delete stored image for page %s in chapter %s",
            page_id,
            chapter_id,
        )
        warnings.append(
            "The page was removed from the database, but its image could "
            "not be deleted from storage."
        )

    updated = await _reload_chapter_with_pages(session, chapter_id)
    logger.info(
        "Deleted page %s from chapter %s; %s pages remain",
        page_id,
        chapter_id,
        len(updated.pages),
    )
    return updated, warnings


async def reorder_pages(
    session: AsyncSession,
    project_id: int,
    chapter_id: int,
    page_ids: list[int],
) -> Chapter:
    """Reorder chapter pages using an explicit page ID sequence."""
    chapter = await _get_chapter_with_pages(session, project_id, chapter_id)
    pages_by_id = {page.id: page for page in chapter.pages}

    if len(page_ids) != len(pages_by_id):
        raise InvalidPageOrderError("Reorder request must include every page once")

    if len(set(page_ids)) != len(page_ids):
        raise InvalidPageOrderError("Duplicate page IDs are not allowed")

    ordered_pages: list[Page] = []
    for page_id in page_ids:
        page = pages_by_id.get(page_id)
        if page is None:
            raise InvalidPageOrderError(f"Page {page_id} does not belong to this chapter")
        ordered_pages.append(page)

    for index, page in enumerate(ordered_pages, start=1):
        page.page_number = -index
    await session.flush()

    for index, page in enumerate(ordered_pages, start=1):
        page.page_number = index

    await session.commit()

    updated = await _reload_chapter_with_pages(session, chapter_id)
    logger.info("Reordered pages for chapter %s", chapter_id)
    return updated
