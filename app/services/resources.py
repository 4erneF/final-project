from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Resource
from app.repositories.resources import add_resource


async def create_resource(session: AsyncSession, name: str, capacity: int, is_active: bool):
    async with session.begin():
        room = Resource(name=name, capacity=capacity, is_active=is_active)
        return await add_resource(session, room)
