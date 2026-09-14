"""ZIP chapter upload endpoint tests."""

import io
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chapter import Chapter
from app.models.project import Project
from tests.helpers import make_test_image


def _build_zip(entries: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def _upload_zip(
    client: TestClient,
    project_id: int,
    chapter_number: int,
    zip_bytes: bytes,
    filename: str = "chapter.zip",
):
    return client.post(
        f"/api/projects/{project_id}/chapters/upload",
        data={"chapter_number": str(chapter_number)},
        files={"file": (filename, zip_bytes, "application/zip")},
    )


def test_valid_zip_upload(client: TestClient, project: Project, storage_root: Path) -> None:
    """Valid ZIP upload creates chapter and pages via ingestion service."""
    zip_bytes = _build_zip(
        {
            "002.jpg": make_test_image(200, 300),
            "001.jpg": make_test_image(100, 200),
        }
    )
    response = _upload_zip(client, project.id, 20, zip_bytes)

    assert response.status_code == 201
    payload = response.json()
    assert payload["chapter_number"] == 20
    assert [page["page_number"] for page in payload["pages"]] == [1, 2]
    assert (storage_root / payload["pages"][0]["image_path"]).is_file()


def test_zip_with_unsupported_files(client: TestClient, project: Project) -> None:
    """Unsupported files inside ZIP are ignored; images still import."""
    zip_bytes = _build_zip(
        {
            "001.jpg": make_test_image(),
            "notes.txt": b"hello",
            "002.png": make_test_image(image_format="PNG"),
        }
    )
    response = _upload_zip(client, project.id, 21, zip_bytes)

    assert response.status_code == 201
    assert len(response.json()["pages"]) == 2


def test_empty_zip_rejected(client: TestClient, project: Project) -> None:
    """Empty ZIP archives are rejected."""
    response = _upload_zip(client, project.id, 22, _build_zip({}))

    assert response.status_code == 422


def test_corrupt_zip_rejected(client: TestClient, project: Project) -> None:
    """Corrupt ZIP archives are rejected."""
    response = _upload_zip(client, project.id, 23, b"not-a-zip")

    assert response.status_code == 422


def test_path_traversal_zip_rejected(client: TestClient, project: Project) -> None:
    """ZIP entries with traversal paths are rejected."""
    zip_bytes = _build_zip({"../001.jpg": make_test_image()})
    response = _upload_zip(client, project.id, 24, zip_bytes)

    assert response.status_code == 422


def test_duplicate_chapter_zip_returns_409(client: TestClient, project: Project) -> None:
    """Duplicate chapter numbers return conflict for ZIP uploads."""
    zip_bytes = _build_zip({"001.jpg": make_test_image()})
    first = _upload_zip(client, project.id, 25, zip_bytes)
    second = _upload_zip(client, project.id, 25, zip_bytes)

    assert first.status_code == 201
    assert second.status_code == 409


def test_missing_project_zip_returns_404(client: TestClient) -> None:
    """ZIP upload to missing project returns 404."""
    zip_bytes = _build_zip({"001.jpg": make_test_image()})
    response = _upload_zip(client, 999999, 1, zip_bytes)

    assert response.status_code == 404


def test_non_zip_extension_rejected(client: TestClient, project: Project) -> None:
    """Uploads must use a .zip filename."""
    response = client.post(
        f"/api/projects/{project.id}/chapters/upload",
        data={"chapter_number": "26"},
        files={"file": ("chapter.rar", b"data", "application/octet-stream")},
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_zip_upload_reuses_ingestion_service(
    db_session: AsyncSession,
    storage_root: Path,
    project: Project,
) -> None:
    """ZIP endpoint persists the same chapter/page records as direct ingestion."""
    from app.config.settings import settings
    from app.services.ingestion.chapter_ingestion import ChapterIngestionService
    from app.services.ingestion.zip_extraction import extract_image_uploads
    from app.services.storage.local import LocalStorage

    zip_bytes = _build_zip({"001.jpg": make_test_image(), "002.jpg": make_test_image()})
    uploads = extract_image_uploads(
        zip_bytes,
        max_archive_bytes=settings.max_zip_size_bytes,
        max_uncompressed_bytes=settings.max_zip_uncompressed_bytes,
        max_files=settings.max_pages_per_chapter,
        max_expansion_ratio=settings.max_zip_expansion_ratio,
        max_member_bytes=settings.max_page_size_bytes,
    )
    service = ChapterIngestionService(db_session, LocalStorage(storage_root), settings)
    chapter = await service.ingest_chapter(
        project_id=project.id,
        chapter_number=27,
        title="ZIP Service",
        summary=None,
        uploads=uploads,
    )

    result = await db_session.execute(select(Chapter).where(Chapter.id == chapter.id))
    stored = result.scalar_one()
    assert len(stored.pages) == 2
