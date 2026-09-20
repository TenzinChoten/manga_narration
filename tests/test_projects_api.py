"""Project API endpoint tests."""

from fastapi.testclient import TestClient


def test_create_project(client: TestClient) -> None:
    """POST /api/projects creates a project."""
    response = client.post(
        "/api/projects",
        json={"name": "Solo Leveling", "description": "Hunter manhwa"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Solo Leveling"
    assert data["description"] == "Hunter manhwa"
    assert data["id"] is not None
    assert "created_at" in data
    assert "updated_at" in data


def test_get_project(client: TestClient) -> None:
    """GET /api/projects/{id} returns a created project."""
    create_response = client.post(
        "/api/projects",
        json={"name": "Tower of God"},
    )
    project_id = create_response.json()["id"]

    response = client.get(f"/api/projects/{project_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Tower of God"
    assert response.json()["id"] == project_id


def test_get_project_not_found(client: TestClient) -> None:
    """GET /api/projects/{id} returns 404 for missing project."""
    response = client.get("/api/projects/999999")

    assert response.status_code == 404


def test_list_projects(client: TestClient) -> None:
    """GET /api/projects returns multiple independent projects."""
    client.post("/api/projects", json={"name": "Project Alpha"})
    client.post("/api/projects", json={"name": "Project Beta"})

    response = client.get("/api/projects")

    assert response.status_code == 200
    names = {project["name"] for project in response.json()}
    assert "Project Alpha" in names
    assert "Project Beta" in names


def test_update_project_name(client: TestClient) -> None:
    """PATCH /api/projects/{id} renames an existing project."""
    create_res = client.post("/api/projects", json={"name": "Initial Name", "description": "Original"})
    project_id = create_res.json()["id"]

    patch_res = client.patch(
        f"/api/projects/{project_id}",
        json={"name": "Updated Name"},
    )
    assert patch_res.status_code == 200
    data = patch_res.json()
    assert data["name"] == "Updated Name"
    assert data["description"] == "Original"

    get_res = client.get(f"/api/projects/{project_id}")
    assert get_res.json()["name"] == "Updated Name"


def test_update_project_not_found(client: TestClient) -> None:
    """PATCH /api/projects/{id} returns 404 for missing project."""
    patch_res = client.patch(
        "/api/projects/999999",
        json={"name": "New Name"},
    )
    assert patch_res.status_code == 404


def test_update_project_empty_name_rejected(client: TestClient) -> None:
    """PATCH /api/projects/{id} rejects empty or whitespace-only name."""
    create_res = client.post("/api/projects", json={"name": "Valid Name"})
    project_id = create_res.json()["id"]

    patch_res = client.patch(
        f"/api/projects/{project_id}",
        json={"name": "   "},
    )
    assert patch_res.status_code == 422


def test_delete_project(client: TestClient, storage_root) -> None:
    """DELETE /api/projects/{id} deletes the project and removes its storage directory."""
    create_res = client.post("/api/projects", json={"name": "Project to Delete"})
    project_id = create_res.json()["id"]

    # Populate dummy storage directory
    project_dir = storage_root / "projects" / str(project_id)
    project_dir.mkdir(parents=True, exist_ok=True)
    dummy_file = project_dir / "test.txt"
    dummy_file.write_text("sample content")
    assert project_dir.exists()

    delete_res = client.delete(f"/api/projects/{project_id}")
    assert delete_res.status_code == 204

    # Verify project is gone from DB
    get_res = client.get(f"/api/projects/{project_id}")
    assert get_res.status_code == 404

    # Verify storage directory was deleted
    assert not project_dir.exists()


def test_delete_project_not_found(client: TestClient) -> None:
    """DELETE /api/projects/{id} returns 404 for missing project."""
    delete_res = client.delete("/api/projects/999999")
    assert delete_res.status_code == 404
