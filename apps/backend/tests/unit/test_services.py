"""Unit tests for services."""

import pytest
from datetime import datetime, timedelta

from app.services.statistics import StatisticsService
from app.services.audit import AuditService, AuditAction, ResourceType


class TestAuditService:
    """Tests for AuditService."""

    @pytest.mark.asyncio
    async def test_create_audit_log(self, db_session):
        """Test creating an audit log entry."""
        service = AuditService(db_session)

        log = await service.log(
            action=AuditAction.CREATE,
            resource_type=ResourceType.PROJECT,
            resource_id="test-id",
            details={"name": "Test Project"},
        )

        assert log.id is not None
        assert log.action == AuditAction.CREATE
        assert log.resource_type == ResourceType.PROJECT

    @pytest.mark.asyncio
    async def test_get_user_logs(self, db_session, test_user):
        """Test getting logs for a user."""
        service = AuditService(db_session)

        # Create some logs
        await service.log(
            action=AuditAction.LOGIN,
            resource_type=ResourceType.USER,
            user_id=test_user.id,
        )
        await service.log(
            action=AuditAction.CREATE,
            resource_type=ResourceType.PROJECT,
            user_id=test_user.id,
        )

        logs = await service.get_user_logs(test_user.id)
        assert len(logs) == 2

    @pytest.mark.asyncio
    async def test_get_resource_logs(self, db_session, test_project):
        """Test getting logs for a resource."""
        service = AuditService(db_session)

        # Create logs for the project
        await service.log(
            action=AuditAction.CREATE,
            resource_type=ResourceType.PROJECT,
            resource_id=test_project.id,
        )
        await service.log(
            action=AuditAction.UPDATE,
            resource_type=ResourceType.PROJECT,
            resource_id=test_project.id,
        )

        logs = await service.get_resource_logs(
            resource_type=ResourceType.PROJECT,
            resource_id=test_project.id,
        )
        assert len(logs) == 2

    @pytest.mark.asyncio
    async def test_count_logs(self, db_session, test_user):
        """Test counting logs."""
        service = AuditService(db_session)

        # Create some logs
        for _ in range(5):
            await service.log(
                action=AuditAction.CREATE,
                resource_type=ResourceType.PROJECT,
                user_id=test_user.id,
            )

        count = await service.count_logs(
            action=AuditAction.CREATE,
            user_id=test_user.id,
        )
        assert count == 5


class TestStatisticsService:
    """Tests for StatisticsService."""

    @pytest.mark.asyncio
    async def test_get_overview_stats(self, db_session):
        """Test getting overview statistics."""
        service = StatisticsService(db_session)
        stats = await service.get_overview_stats()

        assert "projects_count" in stats
        assert "tasks_count" in stats
        assert "images_count" in stats
        assert "annotations_count" in stats
        assert "active_users" in stats

    @pytest.mark.asyncio
    async def test_get_user_stats(self, db_session, test_user):
        """Test getting user statistics."""
        service = StatisticsService(db_session)
        stats = await service.get_user_stats(test_user.id)

        assert stats["user_id"] == str(test_user.id)
        assert "total_annotations" in stats
        assert "approval_rate" in stats

    @pytest.mark.asyncio
    async def test_get_project_stats(self, db_session, test_project):
        """Test getting project statistics."""
        service = StatisticsService(db_session)
        stats = await service.get_project_stats(test_project.id)

        assert stats["project_id"] == str(test_project.id)
        assert stats["project_name"] == test_project.name
        assert "total_tasks" in stats
        assert "completion_rate" in stats

    @pytest.mark.asyncio
    async def test_get_quality_stats(self, db_session, test_project):
        """Test getting quality statistics."""
        service = StatisticsService(db_session)
        stats = await service.get_quality_stats(test_project.id)

        assert stats["project_id"] == str(test_project.id)
        assert "total_reviewed" in stats
        assert "approval_rate" in stats
        assert "label_distribution" in stats
        assert "annotator_performance" in stats
