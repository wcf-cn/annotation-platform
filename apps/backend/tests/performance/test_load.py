"""Locust performance test configuration."""

from locust import HttpUser, task, between


class AnnotationPlatformUser(HttpUser):
    """Simulated user for performance testing."""

    wait_time = between(1, 3)

    def on_start(self):
        """Login at the start of each user session."""
        self.token = None
        self.login()

    def login(self):
        """Login and get access token."""
        response = self.client.post(
            "/api/auth/login",
            data={"username": "testuser", "password": "password123"},
        )
        if response.status_code == 200:
            self.token = response.json().get("access_token")

    def get_headers(self):
        """Get authorization headers."""
        if self.token:
            return {"Authorization": f"Bearer {self.token}"}
        return {}

    @task(10)
    def get_projects(self):
        """Get list of projects."""
        self.client.get("/api/projects/", headers=self.get_headers())

    @task(10)
    def get_tasks(self):
        """Get list of tasks."""
        self.client.get("/api/tasks/", headers=self.get_headers())

    @task(5)
    def get_overview_stats(self):
        """Get overview statistics."""
        self.client.get("/api/stats/overview", headers=self.get_headers())

    @task(3)
    def get_user_stats(self):
        """Get user statistics."""
        # Replace with actual user ID
        self.client.get("/api/stats/users/test-user-id", headers=self.get_headers())

    @task(2)
    def create_project(self):
        """Create a new project."""
        self.client.post(
            "/api/projects/",
            headers=self.get_headers(),
            json={
                "name": f"Performance Test Project",
                "description": "Created by Locust",
                "annotation_types": ["bbox"],
            },
        )

    @task(1)
    def health_check(self):
        """Health check endpoint."""
        self.client.get("/health")


class AdminUser(HttpUser):
    """Simulated admin user for performance testing."""

    wait_time = between(2, 5)

    def on_start(self):
        """Login as admin."""
        self.token = None
        self.login_admin()

    def login_admin(self):
        """Login as admin and get access token."""
        response = self.client.post(
            "/api/auth/login",
            data={"username": "admin", "password": "admin123"},
        )
        if response.status_code == 200:
            self.token = response.json().get("access_token")

    def get_headers(self):
        """Get authorization headers."""
        if self.token:
            return {"Authorization": f"Bearer {self.token}"}
        return {}

    @task(5)
    def get_audit_logs(self):
        """Get audit logs."""
        self.client.get("/api/audit/logs", headers=self.get_headers())

    @task(3)
    def export_stats(self):
        """Export statistics."""
        self.client.get("/api/stats/export?format=excel", headers=self.get_headers())

    @task(5)
    def get_quality_stats(self):
        """Get quality statistics for projects."""
        # Replace with actual project ID
        self.client.get(
            "/api/stats/projects/test-project-id/quality",
            headers=self.get_headers(),
        )
