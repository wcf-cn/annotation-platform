"""Integration tests for tasks API."""

import pytest
from httpx import AsyncClient


class TestTasksAPI:
    """Tests for tasks endpoints."""

    @pytest.mark.asyncio
    async def test_list_tasks(self, client: AsyncClient, auth_headers):
        """Test listing tasks."""
        response = await client.get("/api/tasks/", headers=auth_headers)
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_create_task(self, client: AsyncClient, auth_headers, test_project):
        """Test creating a task."""
        response = await client.post(
            "/api/tasks/",
            headers=auth_headers,
            json={
                "project_id": str(test_project.id),
                "name": "Test Task",
                "description": "A test task",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Test Task"

    @pytest.mark.asyncio
    async def test_assign_task(self, client: AsyncClient, auth_headers, test_project, test_user):
        """Test assigning a task to a user."""
        # Create task first
        create_response = await client.post(
            "/api/tasks/",
            headers=auth_headers,
            json={
                "project_id": str(test_project.id),
                "name": "Task to Assign",
            },
        )
        task_id = create_response.json()["id"]

        # Assign task
        response = await client.put(
            f"/api/tasks/{task_id}",
            headers=auth_headers,
            json={"assignee_id": str(test_user.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["assignee_id"] == str(test_user.id)

    @pytest.mark.asyncio
    async def test_update_task_status(self, client: AsyncClient, auth_headers, test_project):
        """Test updating task status."""
        # Create task first
        create_response = await client.post(
            "/api/tasks/",
            headers=auth_headers,
            json={
                "project_id": str(test_project.id),
                "name": "Task for Status Update",
            },
        )
        task_id = create_response.json()["id"]

        # Update status
        response = await client.put(
            f"/api/tasks/{task_id}",
            headers=auth_headers,
            json={"status": "in_progress"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"
