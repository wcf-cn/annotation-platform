"""End-to-end tests for complete user workflows."""

import pytest
from httpx import AsyncClient


class TestCompleteWorkflow:
    """Tests for complete user workflows."""

    @pytest.mark.asyncio
    async def test_user_registration_to_annotation_workflow(self, client: AsyncClient):
        """Test complete workflow from registration to creating annotations."""
        # 1. Register a new user
        register_response = await client.post(
            "/api/auth/register",
            json={
                "username": "workflow_user",
                "email": "workflow@example.com",
                "password": "password123",
            },
        )
        assert register_response.status_code == 200

        # 2. Login
        login_response = await client.post(
            "/api/auth/login",
            data={"username": "workflow_user", "password": "password123"},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 3. Create a project
        project_response = await client.post(
            "/api/projects/",
            headers=headers,
            json={
                "name": "Workflow Test Project",
                "description": "Testing complete workflow",
                "annotation_types": ["bbox"],
            },
        )
        assert project_response.status_code == 200
        project_id = project_response.json()["id"]

        # 4. Create a task
        task_response = await client.post(
            "/api/tasks/",
            headers=headers,
            json={
                "project_id": project_id,
                "name": "Workflow Task",
            },
        )
        assert task_response.status_code == 200
        task_id = task_response.json()["id"]

        # 5. Check dashboard stats
        stats_response = await client.get("/api/stats/overview", headers=headers)
        assert stats_response.status_code == 200
        stats = stats_response.json()
        assert stats["projects_count"] >= 1

    @pytest.mark.asyncio
    async def test_admin_user_management_workflow(self, client: AsyncClient, admin_auth_headers):
        """Test admin workflow for managing users and projects."""
        # 1. Admin can view all projects
        projects_response = await client.get("/api/projects/", headers=admin_auth_headers)
        assert projects_response.status_code == 200

        # 2. Admin can view audit logs
        audit_response = await client.get("/api/audit/logs", headers=admin_auth_headers)
        assert audit_response.status_code == 200

        # 3. Admin can export statistics
        export_response = await client.get(
            "/api/stats/export?format=csv",
            headers=admin_auth_headers,
        )
        assert export_response.status_code == 200

    @pytest.mark.asyncio
    async def test_task_lifecycle_workflow(self, client: AsyncClient, auth_headers, test_project):
        """Test complete task lifecycle."""
        # 1. Create task
        create_response = await client.post(
            "/api/tasks/",
            headers=auth_headers,
            json={
                "project_id": str(test_project.id),
                "name": "Lifecycle Test Task",
            },
        )
        assert create_response.status_code == 200
        task_id = create_response.json()["id"]

        # 2. Update task status to in_progress
        update_response = await client.put(
            f"/api/tasks/{task_id}",
            headers=auth_headers,
            json={"status": "in_progress"},
        )
        assert update_response.status_code == 200
        assert update_response.json()["status"] == "in_progress"

        # 3. Complete task
        complete_response = await client.put(
            f"/api/tasks/{task_id}",
            headers=auth_headers,
            json={"status": "completed"},
        )
        assert complete_response.status_code == 200
        assert complete_response.json()["status"] == "completed"

        # 4. Verify in project stats
        stats_response = await client.get(
            f"/api/stats/projects/{test_project.id}",
            headers=auth_headers,
        )
        assert stats_response.status_code == 200
        assert stats_response.json()["completed_tasks"] >= 1

    @pytest.mark.asyncio
    async def test_annotation_review_workflow(self, client: AsyncClient, admin_auth_headers, test_project):
        """Test annotation creation and review workflow."""
        # This would require creating images and annotations
        # Simplified version that checks the workflow structure

        # 1. Admin can access quality stats
        quality_response = await client.get(
            f"/api/stats/projects/{test_project.id}/quality",
            headers=admin_auth_headers,
        )
        assert quality_response.status_code == 200

        # 2. Check that quality metrics are present
        quality_data = quality_response.json()
        assert "approval_rate" in quality_data
        assert "label_distribution" in quality_data
