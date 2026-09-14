"""Domain model and constraint tests."""

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chapter import Chapter
from app.models.project import Project


@pytest.mark.asyncio
async def test_create_chapter_for_project(db_session: AsyncSession) -> None:
    """A chapter belongs to exactly one project."""
    project = Project(name="Test Manga")
    db_session.add(project)
    await db_session.flush()

    chapter = Chapter(
        project_id=project.id,
        chapter_number=1,
        title="The Beginning",
    )
    db_session.add(chapter)
    await db_session.flush()

    result = await db_session.execute(
        select(Chapter).where(Chapter.project_id == project.id)
    )
    chapters = result.scalars().all()

    assert len(chapters) == 1
    assert chapters[0].chapter_number == 1
    assert chapters[0].project_id == project.id


@pytest.mark.asyncio
async def test_chapter_number_unique_per_project(db_session: AsyncSession) -> None:
    """Duplicate (project_id, chapter_number) is rejected by PostgreSQL."""
    project = Project(name="Unique Chapter Test")
    db_session.add(project)
    await db_session.flush()

    db_session.add(Chapter(project_id=project.id, chapter_number=1))
    await db_session.flush()

    db_session.add(Chapter(project_id=project.id, chapter_number=1))

    with pytest.raises(IntegrityError):
        await db_session.flush()


@pytest.mark.asyncio
async def test_same_chapter_number_allowed_across_projects(
    db_session: AsyncSession,
) -> None:
    """Different projects may reuse the same chapter number."""
    project_a = Project(name="Project A")
    project_b = Project(name="Project B")
    db_session.add_all([project_a, project_b])
    await db_session.flush()

    db_session.add_all(
        [
            Chapter(project_id=project_a.id, chapter_number=1),
            Chapter(project_id=project_b.id, chapter_number=1),
        ]
    )
    await db_session.flush()

    result = await db_session.execute(select(Chapter))
    assert len(result.scalars().all()) == 2


@pytest.mark.asyncio
async def test_delete_project_cascades_chapters(db_session: AsyncSession) -> None:
    """Deleting a project removes its chapters (no orphans)."""
    project = Project(name="Cascade Test")
    db_session.add(project)
    await db_session.flush()

    db_session.add(Chapter(project_id=project.id, chapter_number=1))
    await db_session.flush()

    await db_session.delete(project)
    await db_session.flush()

    result = await db_session.execute(select(Chapter))
    assert result.scalars().all() == []
