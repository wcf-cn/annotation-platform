"""Tests for image upload functionality."""

import io
import uuid
from unittest.mock import patch, MagicMock

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select

from app.main import app
from app.core.database import async_session_maker
from app.core.security import get_password_hash, create_access_token
from app.models.user import User
from app.models.project import Project


@pytest.fixture
async def test_user():
    """Create a test user."""
    async with async_session_maker() as session:
        user = User(
            username="image_test_user",
            email="image_test@example.com",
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
async def test_manager():
    """Create a test manager user."""
    async with async_session_maker() as session:
        user = User(
            username="image_test_manager",
            email="image_manager@example.com",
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
async def test_project(test_manager):
    """Create a test project."""
    async with async_session_maker() as session:
        project = Project(
            name="Test Image Project",
            description="A test project for image tests",
            annotation_types=["bbox"],
            label_schema={"categories": []},
            creator_id=test_manager.id,
        )
        session.add(project)
        await session.commit()
        await session.refresh(project)
        yield project
        # Cleanup
        await session.delete(project)
        await session.commit()


@pytest.fixture
def auth_headers(test_user):
    """Generate auth headers for test user."""
    token = create_access_token(test_user.id)
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_upload_image_requires_project_id(test_user, test_project):
    """Test that image upload fails without project_id."""
    # Create auth token
    token = create_access_token(test_user.id)
    headers = {"Authorization": f"Bearer {token}"}

    # Create a test image file
    image_content = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    test_file = ("test.png", io.BytesIO(image_content), "image/png")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Upload without project_id
        files = {"file": test_file}
        response = await client.post(
            "/api/images",
            files=files,
            headers=headers,
        )

    assert response.status_code == 400
    assert "项目 ID 必填" in response.json()["detail"]


@pytest.mark.asyncio
async def test_upload_image_with_valid_project_id(test_user, test_project):
    """Test that image upload succeeds with valid project_id."""
    # Create auth token
    token = create_access_token(test_user.id)
    headers = {"Authorization": f"Bearer {token}"}

    # Create a test image file (minimal PNG)
    image_content = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    test_file = ("test.png", io.BytesIO(image_content), "image/png")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Upload with project_id
        files = {"file": test_file}
        response = await client.post(
            "/api/images",
            files=files,
            params={"project_id": str(test_project.id)},
            headers=headers,
        )

    assert response.status_code == 201
    data = response.json()
    assert data["project_id"] == str(test_project.id)

    # Cleanup: delete the uploaded image file
    import os
    from app.core.config import settings

    upload_dir = os.path.join(settings.UPLOAD_DIR, "images")
    # Find and delete test files
    if os.path.exists(upload_dir):
        for f in os.listdir(upload_dir):
            if f.startswith("test") or f.endswith(".png"):
                try:
                    os.remove(os.path.join(upload_dir, f))
                except Exception:
                    pass


@pytest.mark.asyncio
async def test_upload_image_with_invalid_project_id(test_user):
    """Test that image upload fails with non-existent project_id."""
    # Create auth token
    token = create_access_token(test_user.id)
    headers = {"Authorization": f"Bearer {token}"}

    # Create a test image file
    image_content = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    test_file = ("test.png", io.BytesIO(image_content), "image/png")

    fake_project_id = uuid.uuid4()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        files = {"file": test_file}
        response = await client.post(
            "/api/images",
            files=files,
            params={"project_id": str(fake_project_id)},
            headers=headers,
        )

    assert response.status_code == 404
    assert "项目不存在" in response.json()["detail"]


@pytest.mark.asyncio
async def test_list_images_filter_by_project(test_user, test_project):
    """Test that image list can be filtered by project_id."""
    # Create auth token
    token = create_access_token(test_user.id)
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # List images without filter
        response = await client.get("/api/images", headers=headers)
        assert response.status_code == 200

        # List images with project filter
        response = await client.get(
            "/api/images",
            params={"project_id": str(test_project.id)},
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
