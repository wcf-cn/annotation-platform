"""Unit tests for statistics calculations."""

import pytest
from datetime import datetime, timedelta

from app.services.statistics import StatisticsService


class TestStatisticsCalculations:
    """Tests for statistics calculations."""

    @pytest.mark.asyncio
    async def test_completion_rate_calculation(self, db_session, test_project):
        """Test that completion rate is calculated correctly."""
        service = StatisticsService(db_session)
        stats = await service.get_project_stats(test_project.id)

        # Should be 0% when no tasks exist
        assert stats["completion_rate"] == 0.0

    @pytest.mark.asyncio
    async def test_approval_rate_calculation(self, db_session, test_user):
        """Test that approval rate is calculated correctly."""
        service = StatisticsService(db_session)
        stats = await service.get_user_stats(test_user.id)

        # Should be 0% when no annotations exist
        assert stats["approval_rate"] == 0.0

    @pytest.mark.asyncio
    async def test_daily_trend_returns_list(self, db_session, test_user):
        """Test that daily trend returns a list."""
        service = StatisticsService(db_session)
        stats = await service.get_user_stats(test_user.id, days=7)

        assert isinstance(stats["daily_trend"], list)

    @pytest.mark.asyncio
    async def test_task_progress_returns_list(self, db_session, test_project):
        """Test that task progress returns a list."""
        service = StatisticsService(db_session)
        stats = await service.get_project_stats(test_project.id)

        assert isinstance(stats["task_progress"], list)

    @pytest.mark.asyncio
    async def test_label_distribution_returns_list(self, db_session, test_project):
        """Test that label distribution returns a list."""
        service = StatisticsService(db_session)
        stats = await service.get_quality_stats(test_project.id)

        assert isinstance(stats["label_distribution"], list)
        assert isinstance(stats["annotator_performance"], list)
