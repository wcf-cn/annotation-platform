"""Tests for task creation flow."""

import uuid
from datetime import datetime, timedelta

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select

from app.main import app
from app.core.database import async_session_maker
from app.core.security import get_password_hash, create_access_token
from app.models.user import User
from app.models.project import Project
from app.models.task import Task, TaskImage
from app.models.image import Image


@pytest.fixture
async def test_manager():
    """Create a test manager user."""
    async with async_session_maker() as session:
        user = User(
            username="task_manager",
            email="task_manager@example.com",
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
            username="task_annotator",
            email="task_annotator@example.com",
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
            username="task_reviewer",
            email="task_reviewer@example.com",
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


@pytest.fixture
async def test_project_for_task(test_manager):
    """Create a test project for task creation."""
    async with async_session_maker() as session:
        project = Project(
            name="Task Test Project",
            description="A test project for task tests",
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
async def test_images(test_project_for_task, test_manager):
    """Create test images for task tests."""
    async with async_session_maker() as session:
        images = []
        for i in range(3):
            image = Image(
                filename=f"task_test_{i}.png",
                original_filename=f"task_test_{i}.png",
                file_path=f"/tmp/task_test_{i}.png",
                file_size=1000,
                width=100,
                height=100,
                format="png",
                checksum=f"checksum_task_{i}",
                project_id=test_project_for_task.id,
                uploaded_by=test_manager.id,
            )
            session.add(image)
            images.append(image)
        await session.commit()
        for img in images:
            await session.refresh(img)
        yield images
        # Cleanup
        for image in images:
            await session.delete(image)
        await session.commit()


@pytest.mark.asyncio
async def test_create_task_with_all_fields(
    test_manager, test_annotator, test_reviewer, test_project_for_task, test_images
):
    """Test creating a task with assignee, reviewer, images, and due_date."""
    # Create auth token
    token = create_access_token(test_manager.id)
    headers = {"Authorization": f"Bearer {token}"}

    due_date = datetime.utcnow() + timedelta(days=7)

    task_data = {
        "name": "Complete Task Test",
        "description": "A test task with all fields",
        "project_id": str(test_project_for_task.id),
        "assignee_id": str(test_annotator.id),
        "reviewer_id": str(test_reviewer.id),
        "image_ids": [str(img.id) for img in test_images],
        "due_date": due_date.isoformat(),
        "priority": 1,
    }

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/tasks",
            json=task_data,
            headers=headers,
        )

    assert response.status_code == 201
    data = response.json()

    # Verify all fields are set correctly
    assert data["name"] == "Complete Task Test"
    assert data["project_id"] == str(test_project_for_task.id)
    assert data["assignee_id"] == str(test_annotator.id)
    assert data["reviewer_id"] == str(test_reviewer.id)
    assert data["priority"] == 1
    assert data["status"] == "pending"

    # Cleanup
    async with async_session_maker() as session:
        # Delete task images first
        result = await session.execute(
            select(TaskImage).where(TaskImage.task_id == uuid.UUID(data["id"]))
        )
        for ti in result.scalars().all():
            await session.delete(ti)
        # Delete task
        result = await session.execute(
            select(Task).where(Task.id == uuid.UUID(data["id"]))
        )
        task = result.scalar_one()
        await session.delete(task)
        await session.commit()


@pytest.mark.asyncio
async def test_create_task_without_assignee(test_manager, test_project_for_task):
    """Test creating a task without assignee (should still work)."""
    # Create auth token
    token = create_access_token(test_manager.id)
    headers = {"Authorization": f"Bearer {token}"}

    task_data = {
        "name": "Task Without Assignee",
        "description": "A test task without assignee",
        "project_id": str(test_project_for_task.id),
        "image_ids": [],
    }

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/tasks",
            json=task_data,
            headers=headers,
        )

    assert response.status_code == 201
    data = response.json()
    assert data["assignee_id"] is None
    assert data["reviewer_id"] is None

    # Cleanup
    async with async_session_maker() as session:
        result = await session.execute(
            select(Task).where(Task.id == uuid.UUID(data["id"]))
        )
        task = result.scalar_one()
        await session.delete(task)
        await session.commit()


@pytest.mark.asyncio
async def test_create_task_with_images(
    test_manager, test_annotator, test_project_for_task, test_images
):
    """Test that task creation correctly associates images."""
    # Create auth token
    token = create_access_token(test_manager.id)
    headers = {"Authorization": f"Bearer {token}"}

    task_data = {
        "name": "Task With Images",
        "description": "A test task with images",
        "project_id": str(test_project_for_task.id),
        "assignee_id": str(test_annotator.id),
        "image_ids": [str(test_images[0].id), str(test_images[1].id)],
    }

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/tasks",
            json=task_data,
            headers=headers,
        )

    assert response.status_code == 201
    task_id = response.json()["id"]

    # Verify images are associated via TaskImage
    async with async_session_maker() as session:
        result = await session.execute(
            select(TaskImage).where(TaskImage.task_id == uuid.UUID(task_id))
        )
        task_images = result.scalars().all()
        assert len(task_images) == 2

        # Verify order is preserved
        image_ids = [ti.image_id for ti in sorted(task_images, key=lambda x: x.order)]
        assert str(image_ids[0]) == str(test_images[0].id)
        assert str(image_ids[1]) == str(test_images[1].id)

    # Cleanup
    async with async_session_maker() as session:
        for ti in task_images:
            await session.delete(ti)
        result = await session.execute(
            select(Task).where(Task.id == uuid.UUID(task_id))
        )
        task = result.scalar_one()
        await session.delete(task)
        await session.commit()


@pytest.mark.asyncio
async def test_create_task_with_due_date(
    test_manager, test_project_for_task
):
    """Test that task creation correctly stores due_date."""
    # Create auth token
    token = create_access_token(test_manager.id)
    headers = {"Authorization": f"Bearer {token}"}

    due_date = datetime.utcnow() + timedelta(days=14)

    task_data = {
        "name": "Task With Due Date",
        "description": "A test task with due date",
        "project_id": str(test_project_for_task.id),
        "image_ids": [],
        "due_date": due_date.isoformat(),
    }

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/tasks",
            json=task_data,
            headers=headers,
        )

    assert response.status_code == 201
    data = response.json()
    assert data["due_date"] is not None

    # Cleanup
    async with async_session_maker() as session:
        result = await session.execute(
            select(Task).where(Task.id == uuid.UUID(data["id"]))
        )
        task = result.scalar_one()
        await session.delete(task)
        await session.commit()


@pytest.mark.asyncio
async def test_annotator_cannot_create_task(test_annotator, test_project_for_task):
    """Test that annotator role cannot create tasks."""
    # Create auth token for annotator
    token = create_access_token(test_annotator.id)
    headers = {"Authorization": f"Bearer {token}"}

    task_data = {
        "name": "Unauthorized Task",
        "description": "This should fail",
        "project_id": str(test_project_for_task.id),
        "image_ids": [],
    }

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/tasks",
            json=task_data,
            headers=headers,
        )

    assert response.status_code == 403
