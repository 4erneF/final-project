from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Resource


async def lock_resource(session: AsyncSession, resource_id: int) -> Resource | None:
    """Вызывать внутри транзакции перед проверкой и занятием слота."""
    query = select(Resource).where(Resource.id == resource_id).with_for_update()
    return await session.scalar(query)


async def add_resource(session: AsyncSession, resource: Resource):
    session.add(resource)
    await session.flush()
    return resource
