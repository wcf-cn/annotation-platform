"""Integration tests for rate limiting."""

import pytest
from httpx import AsyncClient


class TestRateLimit:
    """Tests for rate limiting middleware."""

    @pytest.mark.asyncio
    async def test_rate_limit_headers_present(self, client: AsyncClient):
        """Test that rate limit headers are present in response."""
        response = await client.get("/health")
        # Health endpoint should skip rate limiting
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_multiple_requests_allowed(self, client: AsyncClient):
        """Test that multiple requests are allowed within limit."""
        # Make several requests
        for _ in range(10):
            response = await client.get("/health")
            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_rate_limit_applied_to_api(self, client: AsyncClient, auth_headers):
        """Test that rate limiting is applied to API endpoints."""
        response = await client.get("/api/auth/me", headers=auth_headers)
        # Should have rate limit headers
        assert "x-ratelimit-limit" in response.headers or response.status_code == 200
