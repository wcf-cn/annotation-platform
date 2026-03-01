import pytest
import uuid
from sqlalchemy import select

from app.core.database import async_session_maker
from app.models.user import User
from app.models.project import Project
from app.core.security import get_password_hash


@pytest.mark.asyncio
async def test_create_project():
    async with async_session_maker() as session:
        # Create a user first
        user = User(
            username="project_test",
            email="project_test@example.com",
            password_hash=get_password_hash("password"),
            role="manager",
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # Create project
        project = Project(
            name="Test Project",
            description="A test project",
            annotation_types=["bbox", "classification"],
            label_schema={"categories": [{"name": "cat"}, {"name": "dog"}]},
            creator_id=user.id,
        )
        session.add(project)
        await session.commit()

        result = await session.execute(select(Project).where(Project.name == "Test Project"))
        saved_project = result.scalar_one()

        assert saved_project.name == "Test Project"
        assert "bbox" in saved_project.annotation_types
