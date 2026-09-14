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
