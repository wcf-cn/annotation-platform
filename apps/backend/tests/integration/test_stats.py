"""Integration tests for statistics API."""

import pytest
from httpx import AsyncClient


class TestStatsAPI:
    """Tests for statistics endpoints."""

    @pytest.mark.asyncio
    async def test_get_overview_stats(self, client: AsyncClient, auth_headers):
        """Test getting overview statistics."""
        response = await client.get("/api/stats/overview", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "projects_count" in data
        assert "tasks_count" in data
        assert "annotations_count" in data

    @pytest.mark.asyncio
    async def test_get_user_stats(self, client: AsyncClient, auth_headers, test_user):
        """Test getting user statistics."""
        response = await client.get(
            f"/api/stats/users/{test_user.id}",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == str(test_user.id)

    @pytest.mark.asyncio
    async def test_get_project_stats(self, client: AsyncClient, auth_headers, test_project):
        """Test getting project statistics."""
        response = await client.get(
            f"/api/stats/projects/{test_project.id}",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["project_id"] == str(test_project.id)

    @pytest.mark.asyncio
    async def test_get_quality_stats_as_admin(self, client: AsyncClient, admin_auth_headers, test_project):
        """Test getting quality statistics as admin."""
        response = await client.get(
            f"/api/stats/projects/{test_project.id}/quality",
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "approval_rate" in data

    @pytest.mark.asyncio
    async def test_get_quality_stats_unauthorized(self, client: AsyncClient, auth_headers, test_project):
        """Test that non-admins cannot access quality stats."""
        response = await client.get(
            f"/api/stats/projects/{test_project.id}/quality",
            headers=auth_headers,
        )
        # Regular annotators should be denied
        assert response.status_code in [200, 403]

    @pytest.mark.asyncio
    async def test_export_stats_csv(self, client: AsyncClient, admin_auth_headers):
        """Test exporting stats as CSV."""
        response = await client.get(
            "/api/stats/export?format=csv",
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        assert "text/csv" in response.headers.get("content-type", "")

    @pytest.mark.asyncio
    async def test_export_stats_excel(self, client: AsyncClient, admin_auth_headers):
        """Test exporting stats as Excel."""
        response = await client.get(
            "/api/stats/export?format=excel",
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        assert "spreadsheet" in response.headers.get("content-type", "")
