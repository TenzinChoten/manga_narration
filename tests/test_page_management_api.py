"""HTTP API tests for page reorder and delete."""

from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.page import Page
from app.models.project import Project
from app.services.storage.local import LocalStorage
from tests.helpers import make_test_image
from tests.test_chapter_ingestion import _multipart_files


def _ingest_chapter(
    client: TestClient,
    project_id: int,
    chapter_number: int,
    page_count: int = 3,
) -> dict:
    """Create a chapter with numbered page images via the API."""
    images = [
        (f"{index:03d}.jpg", make_test_image(100 + index, 200 + index))
        for index in range(1, page_count + 1)
    ]
    response = client.post(
        f"/api/projects/{project_id}/chapters",
        data={"chapter_number": str(chapter_number), "title": f"Chapter {chapter_number}"},
        files=_multipart_files(images),
    )
    assert response.status_code == 201
    return response.json()


@pytest.mark.asyncio
async def test_reorder_api_success(
    client: TestClient,
    project: Project,
) -> None:
    """Reorder updates page_number while preserving image_path values."""
    chapter = _ingest_chapter(client, project.id, 50, page_count=3)
    pages = sorted(chapter["pages"], key=lambda page: page["page_number"])
    image_paths = {page["id"]: page["image_path"] for page in pages}

    response = client.put(
        f"/api/projects/{project.id}/chapters/{chapter['id']}/pages/reorder",
        json={"page_ids": [pages[2]["id"], pages[0]["id"], pages[1]["id"]]},
    )

    assert response.status_code == 200
    payload = response.json()
    ordered = sorted(payload["pages"], key=lambda page: page["page_number"])
    assert [page["id"] for page in ordered] == [
        pages[2]["id"],
        pages[0]["id"],
        pages[1]["id"],
    ]
    assert [page["page_number"] for page in ordered] == [1, 2, 3]
    for page in ordered:
        assert page["image_path"] == image_paths[page["id"]]


@pytest.mark.asyncio
async def test_reorder_api_persists_after_refetch(
    client: TestClient,
    project: Project,
) -> None:
    """Reordered page numbers survive a subsequent chapter fetch."""
    chapter = _ingest_chapter(client, project.id, 51, page_count=3)
    pages = sorted(chapter["pages"], key=lambda page: page["page_number"])
    new_order = [pages[2]["id"], pages[0]["id"], pages[1]["id"]]

    put_response = client.put(
        f"/api/projects/{project.id}/chapters/{chapter['id']}/pages/reorder",
        json={"page_ids": new_order},
    )
    assert put_response.status_code == 200

    get_response = client.get(
        f"/api/projects/{project.id}/chapters/{chapter['id']}",
    )
    assert get_response.status_code == 200
    refetched = sorted(get_response.json()["pages"], key=lambda page: page["page_number"])
    assert [page["id"] for page in refetched] == new_order
    assert [page["page_number"] for page in refetched] == [1, 2, 3]


def test_reorder_api_rejects_duplicate_ids(client: TestClient, project: Project) -> None:
    """Duplicate page IDs are rejected."""
    chapter = _ingest_chapter(client, project.id, 52, page_count=3)
    pages = sorted(chapter["pages"], key=lambda page: page["page_number"])

    response = client.put(
        f"/api/projects/{project.id}/chapters/{chapter['id']}/pages/reorder",
        json={"page_ids": [pages[0]["id"], pages[0]["id"], pages[1]["id"]]},
    )

    assert response.status_code == 422


def test_reorder_api_rejects_unknown_page_id(client: TestClient, project: Project) -> None:
    """Unknown page IDs are rejected."""
    chapter = _ingest_chapter(client, project.id, 53, page_count=3)
    pages = sorted(chapter["pages"], key=lambda page: page["page_number"])

    response = client.put(
        f"/api/projects/{project.id}/chapters/{chapter['id']}/pages/reorder",
        json={"page_ids": [pages[0]["id"], pages[1]["id"], 999999]},
    )

    assert response.status_code == 422


def test_reorder_api_rejects_missing_page(client: TestClient, project: Project) -> None:
    """Partial page lists are rejected."""
    chapter = _ingest_chapter(client, project.id, 54, page_count=3)
    pages = sorted(chapter["pages"], key=lambda page: page["page_number"])

    response = client.put(
        f"/api/projects/{project.id}/chapters/{chapter['id']}/pages/reorder",
        json={"page_ids": [pages[0]["id"], pages[1]["id"]]},
    )

    assert response.status_code == 422


def test_reorder_api_rejects_cross_chapter_page_ids(
    client: TestClient,
    project: Project,
) -> None:
    """Chapter A cannot be reordered using pages from Chapter B."""
    chapter_a = _ingest_chapter(client, project.id, 55, page_count=2)
    chapter_b = _ingest_chapter(client, project.id, 56, page_count=2)
    pages_a = sorted(chapter_a["pages"], key=lambda page: page["page_number"])
    pages_b = sorted(chapter_b["pages"], key=lambda page: page["page_number"])

    response = client.put(
        f"/api/projects/{project.id}/chapters/{chapter_a['id']}/pages/reorder",
        json={"page_ids": [pages_a[0]["id"], pages_b[0]["id"]]},
    )

    assert response.status_code == 422

    unchanged = client.get(
        f"/api/projects/{project.id}/chapters/{chapter_a['id']}",
    ).json()
    assert [page["id"] for page in sorted(unchanged["pages"], key=lambda p: p["page_number"])] == [
        pages_a[0]["id"],
        pages_a[1]["id"],
    ]


@pytest.mark.asyncio
async def test_reorder_api_rejects_cross_project(
    client: TestClient,
    db_session: AsyncSession,
) -> None:
    """Project A endpoints cannot reorder pages belonging to Project B."""
    project_a = Project(name="Project A")
    project_b = Project(name="Project B")
    db_session.add_all([project_a, project_b])
    await db_session.flush()

    chapter_a = _ingest_chapter(client, project_a.id, 1, page_count=2)
    chapter_b = _ingest_chapter(client, project_b.id, 1, page_count=2)
    pages_b = sorted(chapter_b["pages"], key=lambda page: page["page_number"])

    response = client.put(
        f"/api/projects/{project_a.id}/chapters/{chapter_a['id']}/pages/reorder",
        json={"page_ids": [pages_b[0]["id"], pages_b[1]["id"]]},
    )
    assert response.status_code == 422

    chapter_a_payload = client.get(
        f"/api/projects/{project_a.id}/chapters/{chapter_a['id']}",
    ).json()
    chapter_b_payload = client.get(
        f"/api/projects/{project_b.id}/chapters/{chapter_b['id']}",
    ).json()
    assert len(chapter_a_payload["pages"]) == 2
    assert len(chapter_b_payload["pages"]) == 2


def test_delete_api_middle_page(
    client: TestClient,
    project: Project,
    storage_root: Path,
) -> None:
    """Deleting a middle page renumbers remaining pages and preserves identities."""
    chapter = _ingest_chapter(client, project.id, 60, page_count=3)
    pages = sorted(chapter["pages"], key=lambda page: page["page_number"])
    image_paths = {page["id"]: page["image_path"] for page in pages}
    middle = pages[1]

    response = client.delete(
        f"/api/projects/{project.id}/chapters/{chapter['id']}/pages/{middle['id']}",
    )

    assert response.status_code == 200
    payload = response.json()
    remaining = sorted(payload["pages"], key=lambda page: page["page_number"])
    assert [page["page_number"] for page in remaining] == [1, 2]
    assert {page["id"] for page in remaining} == {pages[0]["id"], pages[2]["id"]}
    assert remaining[0]["image_path"] == image_paths[pages[0]["id"]]
    assert remaining[1]["image_path"] == image_paths[pages[2]["id"]]
    assert not (storage_root / middle["image_path"]).is_file()


def test_delete_api_first_page(client: TestClient, project: Project) -> None:
    """Deleting the first page compacts numbering."""
    chapter = _ingest_chapter(client, project.id, 61, page_count=3)
    pages = sorted(chapter["pages"], key=lambda page: page["page_number"])
    first = pages[0]

    response = client.delete(
        f"/api/projects/{project.id}/chapters/{chapter['id']}/pages/{first['id']}",
    )

    assert response.status_code == 200
    remaining = sorted(response.json()["pages"], key=lambda page: page["page_number"])
    assert [page["page_number"] for page in remaining] == [1, 2]
    assert remaining[0]["id"] == pages[1]["id"]


def test_delete_api_last_page(client: TestClient, project: Project) -> None:
    """Deleting the last page leaves earlier numbering intact."""
    chapter = _ingest_chapter(client, project.id, 62, page_count=3)
    pages = sorted(chapter["pages"], key=lambda page: page["page_number"])
    last = pages[2]

    response = client.delete(
        f"/api/projects/{project.id}/chapters/{chapter['id']}/pages/{last['id']}",
    )

    assert response.status_code == 200
    remaining = sorted(response.json()["pages"], key=lambda page: page["page_number"])
    assert [page["page_number"] for page in remaining] == [1, 2]
    assert [page["id"] for page in remaining] == [pages[0]["id"], pages[1]["id"]]


def test_delete_api_only_page(client: TestClient, project: Project) -> None:
    """Deleting the only page leaves an empty chapter."""
    chapter = _ingest_chapter(client, project.id, 63, page_count=1)
    only_page = chapter["pages"][0]

    response = client.delete(
        f"/api/projects/{project.id}/chapters/{chapter['id']}/pages/{only_page['id']}",
    )

    assert response.status_code == 200
    assert response.json()["pages"] == []

    get_response = client.get(
        f"/api/projects/{project.id}/chapters/{chapter['id']}",
    )
    assert get_response.status_code == 200
    assert get_response.json()["pages"] == []


def test_delete_api_rejects_cross_chapter(
    client: TestClient,
    project: Project,
) -> None:
    """A page from Chapter B cannot be deleted via Chapter A's endpoint."""
    chapter_a = _ingest_chapter(client, project.id, 64, page_count=2)
    chapter_b = _ingest_chapter(client, project.id, 65, page_count=2)
    page_b = chapter_b["pages"][0]

    response = client.delete(
        f"/api/projects/{project.id}/chapters/{chapter_a['id']}/pages/{page_b['id']}",
    )

    assert response.status_code == 404

    unchanged = client.get(
        f"/api/projects/{project.id}/chapters/{chapter_b['id']}",
    ).json()
    assert len(unchanged["pages"]) == 2


@pytest.mark.asyncio
async def test_delete_api_rejects_cross_project(
    client: TestClient,
    db_session: AsyncSession,
) -> None:
    """Project A endpoints cannot delete pages belonging to Project B."""
    project_a = Project(name="Delete Project A")
    project_b = Project(name="Delete Project B")
    db_session.add_all([project_a, project_b])
    await db_session.flush()

    chapter_a = _ingest_chapter(client, project_a.id, 1, page_count=2)
    chapter_b = _ingest_chapter(client, project_b.id, 1, page_count=2)
    page_b = chapter_b["pages"][0]

    response = client.delete(
        f"/api/projects/{project_a.id}/chapters/{chapter_a['id']}/pages/{page_b['id']}",
    )
    assert response.status_code == 404

    unchanged_b = client.get(
        f"/api/projects/{project_b.id}/chapters/{chapter_b['id']}",
    ).json()
    assert len(unchanged_b["pages"]) == 2


@pytest.mark.asyncio
async def test_delete_api_storage_failure_returns_warning(
    client: TestClient,
    project: Project,
    storage_root: Path,
    db_session: AsyncSession,
) -> None:
    """DB deletion succeeds even when filesystem cleanup fails, with a warning."""
    chapter = _ingest_chapter(client, project.id, 66, page_count=3)
    pages = sorted(chapter["pages"], key=lambda page: page["page_number"])
    target = pages[1]
    storage = LocalStorage(storage_root)

    with patch.object(
        LocalStorage,
        "delete_file",
        side_effect=OSError("disk failure"),
    ):
        response = client.delete(
            f"/api/projects/{project.id}/chapters/{chapter['id']}/pages/{target['id']}",
        )

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["pages"]) == 2
    assert payload["warnings"]
    assert "could not be deleted from storage" in payload["warnings"][0].lower()

    result = await db_session.execute(select(Page).where(Page.id == target["id"]))
    assert result.scalar_one_or_none() is None


@pytest.mark.asyncio
async def test_service_delete_storage_failure(
    db_session: AsyncSession,
    storage_root,
    project: Project,
) -> None:
    """Service-level delete reports warnings when storage cleanup fails."""
    from tests.test_page_management import _create_chapter_with_pages
    from app.services.pages.page_management import delete_page

    chapter = await _create_chapter_with_pages(db_session, storage_root, project, 67)
    pages = sorted(chapter.pages, key=lambda page: page.page_number)
    target = pages[1]
    storage = LocalStorage(storage_root)

    with patch.object(storage, "delete_file", side_effect=OSError("disk failure")):
        updated, warnings = await delete_page(
            db_session,
            storage,
            project.id,
            chapter.id,
            target.id,
        )

    assert len(updated.pages) == 2
    assert warnings
    assert "could not be deleted from storage" in warnings[0].lower()
