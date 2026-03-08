"""Integration tests for projects API."""

import pytest
from httpx import AsyncClient


class TestProjectsAPI:
    """Tests for projects endpoints."""

    @pytest.mark.asyncio
    async def test_list_projects(self, client: AsyncClient, auth_headers, test_project):
        """Test listing projects."""
        response = await client.get("/api/projects/", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    @pytest.mark.asyncio
    async def test_create_project(self, client: AsyncClient, auth_headers):
        """Test creating a project."""
        response = await client.post(
            "/api/projects/",
            headers=auth_headers,
            json={
                "name": "New Project",
                "description": "A new project",
                "annotation_types": ["bbox"],
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "New Project"

    @pytest.mark.asyncio
    async def test_get_project(self, client: AsyncClient, auth_headers, test_project):
        """Test getting a specific project."""
        response = await client.get(
            f"/api/projects/{test_project.id}", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == test_project.name

    @pytest.mark.asyncio
    async def test_update_project(self, client: AsyncClient, auth_headers, test_project):
        """Test updating a project."""
        response = await client.put(
            f"/api/projects/{test_project.id}",
            headers=auth_headers,
            json={"name": "Updated Name"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Name"

    @pytest.mark.asyncio
    async def test_delete_project(self, client: AsyncClient, auth_headers, test_project):
        """Test deleting a project."""
        response = await client.delete(
            f"/api/projects/{test_project.id}", headers=auth_headers
        )
        assert response.status_code == 200

        # Verify it's deleted
        get_response = await client.get(
            f"/api/projects/{test_project.id}", headers=auth_headers
        )
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_unauthorized_access(self, client: AsyncClient):
        """Test accessing projects without authentication."""
        response = await client.get("/api/projects/")
        assert response.status_code == 401
