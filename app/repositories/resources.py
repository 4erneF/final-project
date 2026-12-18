from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Equipment, Resource


async def lock_resource(session: AsyncSession, resource_id: int) -> Resource | None:
    """Вызывать внутри транзакции перед проверкой и занятием слота."""
    query = select(Resource).where(Resource.id == resource_id).with_for_update()
    return await session.scalar(query)


async def add_resource(session: AsyncSession, resource: Resource):
    session.add(resource)
    await session.flush()
    return resource


async def get(session, resource_id):
    return await session.get(Resource, resource_id)


async def page(session, active, limit, offset, equipment=None):
    query = select(Resource)
    if active is not None:
        query = query.where(Resource.is_active == active)
    if equipment is not None:
        query = query.join(Equipment).where(Equipment.kind == equipment)
    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    rows = await session.scalars(query.order_by(Resource.id).limit(limit).offset(offset))
    return rows.all(), total
