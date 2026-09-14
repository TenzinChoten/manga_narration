"""Page delete and reorder tests."""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chapter import Chapter
from app.models.page import Page
from app.models.project import Project
from app.services.pages.page_management import (
    InvalidPageOrderError,
    delete_page,
    reorder_pages,
)
from app.services.storage.local import LocalStorage
from tests.helpers import make_test_image


async def _create_chapter_with_pages(
    db_session: AsyncSession,
    storage_root,
    project: Project,
    chapter_number: int,
    count: int = 3,
) -> Chapter:
    from app.services.ingestion.chapter_ingestion import ChapterIngestionService
    from app.config.settings import settings

    uploads = [
        (f"{index:03d}.jpg", make_test_image(width=100 + index))
        for index in range(1, count + 1)
    ]
    service = ChapterIngestionService(
        db_session,
        LocalStorage(storage_root),
        settings,
    )
    return await service.ingest_chapter(
        project_id=project.id,
        chapter_number=chapter_number,
        title="Manage Pages",
        summary=None,
        uploads=uploads,
    )


@pytest.mark.asyncio
async def test_delete_page_renumbers_remaining(
    db_session: AsyncSession,
    storage_root,
    project: Project,
) -> None:
    """Deleting a page removes it and compacts page numbers."""
    chapter = await _create_chapter_with_pages(db_session, storage_root, project, 41)
    middle_page = sorted(chapter.pages, key=lambda page: page.page_number)[1]
    storage = LocalStorage(storage_root)

    updated, warnings = await delete_page(
        db_session,
        storage,
        project.id,
        chapter.id,
        middle_page.id,
    )

    assert warnings == []
    numbers = sorted(page.page_number for page in updated.pages)
    assert numbers == [1, 2]
    assert not storage.file_exists(middle_page.image_path)


@pytest.mark.asyncio
async def test_reorder_pages(
    db_session: AsyncSession,
    storage_root,
    project: Project,
) -> None:
    """Pages can be reordered by explicit page ID sequence."""
    chapter = await _create_chapter_with_pages(db_session, storage_root, project, 42)
    pages = sorted(chapter.pages, key=lambda page: page.page_number)
    new_order = [pages[2].id, pages[0].id, pages[1].id]

    updated = await reorder_pages(db_session, project.id, chapter.id, new_order)

    assert [page.id for page in sorted(updated.pages, key=lambda p: p.page_number)] == new_order


@pytest.mark.asyncio
async def test_reorder_rejects_incomplete_page_list(
    db_session: AsyncSession,
    storage_root,
    project: Project,
) -> None:
    """Reorder requests must include every page exactly once."""
    chapter = await _create_chapter_with_pages(db_session, storage_root, project, 43)
    pages = sorted(chapter.pages, key=lambda page: page.page_number)

    with pytest.raises(InvalidPageOrderError):
        await reorder_pages(db_session, project.id, chapter.id, [pages[0].id])
