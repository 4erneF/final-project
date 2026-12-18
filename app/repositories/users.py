from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


async def by_username(session: AsyncSession, username: str):
    return await session.scalar(select(User).where(User.username == username))


async def by_id(session: AsyncSession, user_id: int):
    return await session.get(User, user_id)
