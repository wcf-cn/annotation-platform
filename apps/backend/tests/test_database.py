import pytest
from sqlalchemy import text

from app.core.database import async_session_maker


@pytest.mark.asyncio
async def test_database_connection():
    async with async_session_maker() as session:
        result = await session.execute(text("SELECT 1"))
        assert result.scalar() == 1
