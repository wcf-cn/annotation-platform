"""Tests for project detail page statistics."""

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
from app.models.annotation import Annotation


@pytest.fixture
async def test_admin():
    """Create a test admin user."""
    async with async_session_maker() as session:
        user = User(
            username="stats_admin",
            email="stats_admin@example.com",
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
async def test_project_with_data(test_admin):
    """Create a test project with tasks, images, and annotations."""
    async with async_session_maker() as session:
        # Create project
        project = Project(
            name="Stats Test Project",
            description="A test project for statistics",
            annotation_types=["bbox"],
            label_schema={"categories": []},
            creator_id=test_admin.id,
        )
        session.add(project)
        await session.commit()
        await session.refresh(project)

        # Create test annotator
        annotator = User(
            username="stats_annotator",
            email="stats_annotator@example.com",
            password_hash=get_password_hash("password123"),
            role="annotator",
            status="active",
        )
        session.add(annotator)
        await session.commit()
        await session.refresh(annotator)

        # Create test reviewer
        reviewer = User(
            username="stats_reviewer",
            email="stats_reviewer@example.com",
            password_hash=get_password_hash("password123"),
            role="reviewer",
            status="active",
        )
        session.add(reviewer)
        await session.commit()
        await session.refresh(reviewer)

        # Create images
        images = []
        for i in range(3):
            image = Image(
                filename=f"test_{i}.png",
                original_filename=f"test_{i}.png",
                file_path=f"/tmp/test_{i}.png",
                file_size=1000,
                width=100,
                height=100,
                format="png",
                checksum=f"checksum_{i}",
                project_id=project.id,
                uploaded_by=test_admin.id,
            )
            session.add(image)
            images.append(image)
        await session.commit()
        for img in images:
            await session.refresh(img)

        # Create tasks
        tasks = []
        for i in range(2):
            task = Task(
                name=f"Test Task {i}",
                description=f"Test task {i}",
                project_id=project.id,
                assignee_id=annotator.id,
                reviewer_id=reviewer.id,
                status="in_progress",
                priority="medium",
            )
            session.add(task)
            tasks.append(task)
        await session.commit()
        for task in tasks:
            await session.refresh(task)

        # Create task_images relationship
        for idx, task in enumerate(tasks):
            for img_idx, img in enumerate(images[idx * 1 : (idx + 1) * 1]):
                task_image = TaskImage(
                    task_id=task.id,
                    image_id=img.id,
                    order=img_idx,
                )
                session.add(task_image)
        await session.commit()

        # Create annotations
        annotations = []
        for i, task in enumerate(tasks):
            for j in range(2):
                annotation = Annotation(
                    task_id=task.id,
                    image_id=images[i].id,
                    annotator_id=annotator.id,
                    annotation_type="bbox",
                    annotation_data={"bbox": [0, 0, 100, 100]},
                    is_reviewed=(j == 0),  # One reviewed, one not
                )
                session.add(annotation)
                annotations.append(annotation)
        await session.commit()

        yield project

        # Cleanup
        for annotation in annotations:
            await session.delete(annotation)
        for task_image in await session.execute(select(TaskImage)):
            await session.delete(task_image.scalar())
        for task in tasks:
            await session.delete(task)
        for image in images:
            await session.delete(image)
        await session.delete(annotator)
        await session.delete(reviewer)
        await session.delete(project)
        await session.commit()


@pytest.mark.asyncio
async def test_project_detail_returns_statistics(test_admin, test_project_with_data):
    """Test that project detail API returns statistics."""
    # Create auth token
    token = create_access_token(test_admin.id)
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/api/projects/{test_project_with_data.id}",
            headers=headers,
        )

    assert response.status_code == 200
    data = response.json()

    # Verify stats are present
    assert "stats" in data
    stats = data["stats"]

    # Verify expected counts
    assert stats["task_count"] == 2  # We created 2 tasks
    assert stats["image_count"] == 3  # We created 3 images
    assert stats["annotation_count"] == 4  # 2 tasks * 2 annotations each
    assert stats["pending_review_count"] == 2  # Half of annotations are not reviewed


@pytest.mark.asyncio
async def test_project_detail_empty_project_statistics(test_admin):
    """Test that project detail API returns zero statistics for empty project."""
    async with async_session_maker() as session:
        # Create empty project
        project = Project(
            name="Empty Stats Project",
            description="An empty test project",
            annotation_types=["bbox"],
            label_schema={"categories": []},
            creator_id=test_admin.id,
        )
        session.add(project)
        await session.commit()
        await session.refresh(project)

        # Create auth token
        token = create_access_token(test_admin.id)
        headers = {"Authorization": f"Bearer {token}"}

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                f"/api/projects/{project.id}",
                headers=headers,
            )

        assert response.status_code == 200
        data = response.json()

        # Verify stats are all zero
        assert data["stats"]["task_count"] == 0
        assert data["stats"]["image_count"] == 0
        assert data["stats"]["annotation_count"] == 0
        assert data["stats"]["pending_review_count"] == 0

        # Cleanup
        await session.delete(project)
        await session.commit()


@pytest.mark.asyncio
async def test_project_detail_nonexistent_project(test_admin):
    """Test that project detail API returns 404 for non-existent project."""
    # Create auth token
    token = create_access_token(test_admin.id)
    headers = {"Authorization": f"Bearer {token}"}

    fake_project_id = uuid.uuid4()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            f"/api/projects/{fake_project_id}",
            headers=headers,
        )

    assert response.status_code == 404
