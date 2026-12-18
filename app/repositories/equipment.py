from sqlalchemy import func, select

from app.models import Booking, Equipment


async def for_room(session, resource_id):
    query = select(Equipment).where(Equipment.resource_id == resource_id).order_by(Equipment.kind)
    return (await session.scalars(query)).all()


async def get(session, resource_id, kind):
    return await session.get(Equipment, (resource_id, kind))


async def add(session, resource_id, kind):
    item = Equipment(resource_id=resource_id, kind=kind)
    session.add(item)
    await session.flush()
    return item


async def has_bookings(session, resource_id):
    query = select(Booking.id).where(
        Booking.resource_id == resource_id,
        Booking.status != "cancelled",
        Booking.ends_at > func.now(),
    ).limit(1)
    return await session.scalar(query) is not None


async def remove(session, item):
    await session.delete(item)
