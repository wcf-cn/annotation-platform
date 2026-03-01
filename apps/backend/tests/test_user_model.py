import pytest
from sqlalchemy import select

from app.core.database import async_session_maker
from app.models.user import User
from app.core.security import get_password_hash, verify_password


@pytest.mark.asyncio
async def test_create_user():
    async with async_session_maker() as session:
        user = User(
            username="testuser",
            email="test@example.com",
            password_hash=get_password_hash("password123"),
            role="annotator",
        )
        session.add(user)
        await session.commit()

        result = await session.execute(select(User).where(User.username == "testuser"))
        saved_user = result.scalar_one()

        assert saved_user.username == "testuser"
        assert saved_user.email == "test@example.com"
        assert verify_password("password123", saved_user.password_hash)
