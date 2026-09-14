"""Chapter ingestion service and API tests."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.models.chapter import Chapter
from app.models.page import Page
from app.models.project import Project
from app.services.ingestion.chapter_ingestion import ChapterIngestionService
from app.services.ingestion.exceptions import (
    IngestionConflictError,
    IngestionValidationError,
    ProjectNotFoundError,
)
from app.services.storage.local import LocalStorage
from tests.helpers import make_test_image


def _multipart_files(named_images: list[tuple[str, bytes]]) -> list[tuple[str, tuple[str, bytes, str]]]:
    """Build multipart tuples for TestClient uploads."""
    files: list[tuple[str, tuple[str, bytes, str]]] = []
    for filename, content in named_images:
        mime = "image/jpeg"
        if filename.endswith(".png"):
            mime = "image/png"
        elif filename.endswith(".webp"):
            mime = "image/webp"
        files.append(("files", (filename, content, mime)))
    return files


def test_successful_chapter_import(
    client: TestClient,
    project: Project,
    storage_root: Path,
) -> None:
    """Import creates chapter, pages, and stored image files."""
    images = [
        ("001.jpg", make_test_image(800, 1200)),
        ("002.jpg", make_test_image(801, 1201)),
        ("003.jpg", make_test_image(802, 1202)),
    ]
    response = client.post(
        f"/api/projects/{project.id}/chapters",
        data={"chapter_number": "1", "title": "Chapter 1"},
        files=_multipart_files(images),
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["project_id"] == project.id
    assert payload["chapter_number"] == 1
    assert payload["title"] == "Chapter 1"
    assert len(payload["pages"]) == 3
    assert [page["page_number"] for page in payload["pages"]] == [1, 2, 3]
    assert payload["pages"][0]["width"] == 800
    assert payload["pages"][0]["height"] == 1200

    chapter_id = payload["id"]
    for page in payload["pages"]:
        stored = storage_root / page["image_path"]
        assert stored.is_file()
        assert page["image_path"].startswith(
            f"projects/{project.id}/chapters/{chapter_id}/pages/"
        )


def test_numeric_ordering_not_filesystem_order(client: TestClient, project: Project) -> None:
    """Pages are ordered by extracted numbers, not upload order."""
    images = [
        ("010.jpg", make_test_image()),
        ("002.jpg", make_test_image()),
        ("001.jpg", make_test_image()),
    ]
    response = client.post(
        f"/api/projects/{project.id}/chapters",
        data={"chapter_number": "2"},
        files=_multipart_files(images),
    )

    assert response.status_code == 201
    assert [page["page_number"] for page in response.json()["pages"]] == [1, 2, 10]


def test_page_prefix_ordering(client: TestClient, project: Project) -> None:
    """page_001 style filenames import in numeric order."""
    images = [
        ("page_003.jpg", make_test_image()),
        ("page_001.jpg", make_test_image()),
        ("page_002.jpg", make_test_image()),
    ]
    response = client.post(
        f"/api/projects/{project.id}/chapters",
        data={"chapter_number": "3"},
        files=_multipart_files(images),
    )

    assert response.status_code == 201
    assert [page["page_number"] for page in response.json()["pages"]] == [1, 2, 3]


def test_invalid_image_rejected(client: TestClient, project: Project) -> None:
    """Corrupt image bytes are rejected."""
    response = client.post(
        f"/api/projects/{project.id}/chapters",
        data={"chapter_number": "4"},
        files=_multipart_files([("001.jpg", b"not-an-image")]),
    )

    assert response.status_code == 422
    assert "Invalid or corrupt image" in response.json()["detail"]


def test_unsupported_file_type_rejected(client: TestClient, project: Project) -> None:
    """Unsupported extensions are rejected before storage."""
    response = client.post(
        f"/api/projects/{project.id}/chapters",
        data={"chapter_number": "5"},
        files=[("files", ("001.gif", make_test_image(), "image/gif"))],
    )

    assert response.status_code == 422


def test_empty_upload_rejected(client: TestClient, project: Project) -> None:
    """Zero uploaded files returns validation error."""
    response = client.post(
        f"/api/projects/{project.id}/chapters",
        data={"chapter_number": "6"},
        files=[],
    )

    assert response.status_code == 422


def test_missing_project_returns_404(client: TestClient) -> None:
    """Import against a missing project returns 404."""
    response = client.post(
        "/api/projects/999999/chapters",
        data={"chapter_number": "1"},
        files=_multipart_files([("001.jpg", make_test_image())]),
    )

    assert response.status_code == 404


def test_duplicate_chapter_number_returns_409(
    client: TestClient,
    project: Project,
) -> None:
    """Duplicate project/chapter_number pairs are rejected."""
    payload = {
        "data": {"chapter_number": "7"},
        "files": _multipart_files([("001.jpg", make_test_image())]),
    }
    first = client.post(f"/api/projects/{project.id}/chapters", **payload)
    second = client.post(f"/api/projects/{project.id}/chapters", **payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_path_traversal_filename_rejected(client: TestClient, project: Project) -> None:
    """Traversal-style filenames are rejected safely."""
    response = client.post(
        f"/api/projects/{project.id}/chapters",
        data={"chapter_number": "8"},
        files=_multipart_files([("../../001.jpg", make_test_image())]),
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_project_isolation_maintained(
    db_session: AsyncSession,
    storage_root: Path,
) -> None:
    """Chapters and files remain scoped to the correct project."""
    project_a = Project(name="Project A")
    project_b = Project(name="Project B")
    db_session.add_all([project_a, project_b])
    await db_session.flush()

    storage = LocalStorage(storage_root)
    service = ChapterIngestionService(db_session, storage, settings)

    chapter = await service.ingest_chapter(
        project_id=project_a.id,
        chapter_number=1,
        title=None,
        summary=None,
        uploads=[("001.jpg", make_test_image())],
    )

    assert chapter.project_id == project_a.id
    assert chapter.pages[0].image_path.startswith(f"projects/{project_a.id}/")
    assert not (storage_root / f"projects/{project_b.id}").exists()


class FailingStorage(LocalStorage):
    """Storage backend that fails after a configured number of saves."""

    def __init__(self, root: Path, fail_on_call: int) -> None:
        super().__init__(root)
        self.fail_on_call = fail_on_call
        self.calls = 0

    def save_file(self, relative_path: str, content: bytes) -> str:
        self.calls += 1
        if self.calls == self.fail_on_call:
            raise OSError("Simulated storage failure")
        return super().save_file(relative_path, content)


@pytest.mark.asyncio
async def test_failed_import_rolls_back_database(
    db_session: AsyncSession,
    storage_root: Path,
    project: Project,
) -> None:
    """Failed imports leave no chapter or page records behind."""
    storage = FailingStorage(storage_root, fail_on_call=2)
    service = ChapterIngestionService(db_session, storage, settings)

    with pytest.raises(OSError, match="Simulated storage failure"):
        await service.ingest_chapter(
            project_id=project.id,
            chapter_number=99,
            title=None,
            summary=None,
            uploads=[
                ("001.jpg", make_test_image()),
                ("002.jpg", make_test_image()),
                ("003.jpg", make_test_image()),
            ],
        )

    chapters = (
        await db_session.execute(
            select(Chapter).where(
                Chapter.project_id == project.id,
                Chapter.chapter_number == 99,
            )
        )
    ).scalars().all()
    pages = (await db_session.execute(select(Page))).scalars().all()

    assert chapters == []
    assert pages == []


@pytest.mark.asyncio
async def test_failed_import_cleans_up_filesystem(
    db_session: AsyncSession,
    storage_root: Path,
    project: Project,
) -> None:
    """Failed imports remove partially written page files."""
    storage = FailingStorage(storage_root, fail_on_call=2)
    service = ChapterIngestionService(db_session, storage, settings)

    with pytest.raises(OSError):
        await service.ingest_chapter(
            project_id=project.id,
            chapter_number=98,
            title=None,
            summary=None,
            uploads=[
                ("001.jpg", make_test_image()),
                ("002.jpg", make_test_image()),
            ],
        )

    project_dirs = list((storage_root / "projects").glob("*")) if (storage_root / "projects").exists() else []
    assert project_dirs == []


@pytest.mark.asyncio
async def test_service_validates_project_and_conflict(
    db_session: AsyncSession,
    storage_root: Path,
    project: Project,
) -> None:
    """Service raises domain errors for missing project and duplicate chapter."""
    storage = LocalStorage(storage_root)
    service = ChapterIngestionService(db_session, storage, settings)

    with pytest.raises(ProjectNotFoundError):
        await service.ingest_chapter(
            project_id=999999,
            chapter_number=1,
            title=None,
            summary=None,
            uploads=[("001.jpg", make_test_image())],
        )

    await service.ingest_chapter(
        project_id=project.id,
        chapter_number=50,
        title=None,
        summary=None,
        uploads=[("001.jpg", make_test_image())],
    )

    with pytest.raises(IngestionConflictError):
        await service.ingest_chapter(
            project_id=project.id,
            chapter_number=50,
            title=None,
            summary=None,
            uploads=[("001.jpg", make_test_image())],
        )


@pytest.mark.asyncio
async def test_oversized_image_rejected(
    db_session: AsyncSession,
    storage_root: Path,
    project: Project,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Oversized images are rejected using configured limits."""
    storage = LocalStorage(storage_root)
    service = ChapterIngestionService(db_session, storage, settings)
    image = make_test_image(width=800, height=800)

    # [Reason] Force a byte limit below the generated image size for deterministic testing.
    monkeypatch.setattr(
        type(settings),
        "max_page_size_bytes",
        property(lambda self: len(image) - 1),
    )

    with pytest.raises(IngestionValidationError, match="maximum allowed size"):
        await service.ingest_chapter(
            project_id=project.id,
            chapter_number=97,
            title=None,
            summary=None,
            uploads=[("001.jpg", image)],
        )
