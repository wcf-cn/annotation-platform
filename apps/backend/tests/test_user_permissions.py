"""Tests for user list API permissions."""

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select

from app.main import app
from app.core.database import async_session_maker
from app.core.security import get_password_hash, create_access_token
from app.models.user import User


@pytest.fixture
async def test_admin():
    """Create a test admin user."""
    async with async_session_maker() as session:
        user = User(
            username="users_admin",
            email="users_admin@example.com",
            password_hash=get_password_hash("password123"),
            role="admin",
            status="active",
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        yield user
        # Cleanup
        await session.delete(user)
        await session.commit()


@pytest.fixture
async def test_manager():
    """Create a test manager user."""
    async with async_session_maker() as session:
        user = User(
            username="users_manager",
            email="users_manager@example.com",
            password_hash=get_password_hash("password123"),
            role="manager",
            status="active",
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        yield user
        # Cleanup
        await session.delete(user)
        await session.commit()


@pytest.fixture
async def test_annotator():
    """Create a test annotator user."""
    async with async_session_maker() as session:
        user = User(
            username="users_annotator",
            email="users_annotator@example.com",
            password_hash=get_password_hash("password123"),
            role="annotator",
            status="active",
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        yield user
        # Cleanup
        await session.delete(user)
        await session.commit()


@pytest.fixture
async def test_reviewer():
    """Create a test reviewer user."""
    async with async_session_maker() as session:
        user = User(
            username="users_reviewer",
            email="users_reviewer@example.com",
            password_hash=get_password_hash("password123"),
            role="reviewer",
            status="active",
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        yield user
        # Cleanup
        await session.delete(user)
        await session.commit()


@pytest.mark.asyncio
async def test_admin_can_access_user_list(test_admin):
    """Test that admin role can access user list."""
    # Create auth token
    token = create_access_token(test_admin.id)
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/users", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_manager_can_access_user_list(test_manager):
    """Test that manager role can access user list."""
    # Create auth token
    token = create_access_token(test_manager.id)
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/users", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_annotator_cannot_access_user_list(test_annotator):
    """Test that annotator role cannot access user list."""
    # Create auth token
    token = create_access_token(test_annotator.id)
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/users", headers=headers)

    assert response.status_code == 403
    assert "administrators or managers" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_reviewer_cannot_access_user_list(test_reviewer):
    """Test that reviewer role cannot access user list."""
    # Create auth token
    token = create_access_token(test_reviewer.id)
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/users", headers=headers)

    assert response.status_code == 403
    assert "administrators or managers" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_user_list_role_filter(test_admin, test_annotator, test_reviewer, test_manager):
    """Test that user list can be filtered by role."""
    # Create auth token
    token = create_access_token(test_admin.id)
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Filter by annotator role
        response = await client.get(
            "/api/users",
            params={"role": "annotator"},
            headers=headers,
        )

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)

    # All returned users should have annotator role
    for user in data:
        assert user["role"] == "annotator"


@pytest.mark.asyncio
async def test_user_list_status_filter(test_admin):
    """Test that user list can be filtered by status."""
    # Create auth token
    token = create_access_token(test_admin.id)
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Filter by active status
        response = await client.get(
            "/api/users",
            params={"status": "active"},
            headers=headers,
        )

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)

    # All returned users should have active status
    for user in data:
        assert user["status"] == "active"


@pytest.mark.asyncio
async def test_unauthenticated_user_cannot_access_user_list():
    """Test that unauthenticated requests are rejected."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/users")

    assert response.status_code == 401
