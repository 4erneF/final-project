from datetime import timedelta

from sqlalchemy import func, select, update

from app.models import Booking, BookingRequest, User


async def lock_user(session, user_id):
    await session.execute(select(User.id).where(User.id == user_id).with_for_update())


async def previous(session, user_id, key):
    return await session.get(BookingRequest, (user_id, key))


async def save(session, booking):
    session.add(booking)
    await session.flush()


async def get(session, booking_id, lock=False):
    query = select(Booking).where(Booking.id == booking_id)
    return await session.scalar(query.with_for_update() if lock else query)


async def active_count(session, user_id):
    return await session.scalar(select(func.count()).select_from(Booking).where(
        Booking.user_id == user_id, Booking.status != "cancelled", Booking.ends_at > func.now()
    ))


def overlaps(room_id, start, end):
    return (Booking.resource_id == room_id, Booking.status != "cancelled",
            Booking.starts_at < end, Booking.ends_at > start)


async def occupied(session, room_id, start, end):
    query = select(Booking.id).where(*overlaps(room_id, start, end)).limit(1)
    return await session.scalar(query) is not None


async def intervals(session, room_id, start, end):
    query = select(Booking.starts_at, Booking.ends_at).where(
        *overlaps(room_id, start, end)
    ).order_by(Booking.starts_at)
    return (await session.execute(query)).all()


async def expire(session, now):
    query = update(Booking).where(
        Booking.status == "pending", Booking.created_at <= now - timedelta(minutes=15)
    ).values(status="cancelled")
    await session.execute(query)


async def page(session, user_id, resource_id, status, since, until, sort, limit, offset):
    filters = [Booking.user_id == user_id]
    if resource_id is not None:
        filters.append(Booking.resource_id == resource_id)
    if status:
        filters.append(Booking.status == status)
    if since:
        filters.append(Booking.starts_at >= since)
    if until:
        filters.append(Booking.starts_at < until)
    field = Booking.created_at if sort.lstrip("-") == "created_at" else Booking.starts_at
    order = field.desc() if sort.startswith("-") else field.asc()
    total = await session.scalar(select(func.count()).select_from(Booking).where(*filters))
    query = select(Booking).where(*filters).order_by(order, Booking.id).limit(limit).offset(offset)
    return (await session.scalars(query)).all(), total
