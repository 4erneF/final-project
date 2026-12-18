from datetime import datetime, time, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import InvalidBooking, NotFound
from app.repositories import bookings, resources
from app.schemas import Availability, Pagination, Slot
from app.models import Resource
from app.repositories.resources import add_resource
from app.services.bookings import MOSCOW


async def create_resource(session: AsyncSession, name: str, capacity: int, is_active: bool):
    async with session.begin():
        room = Resource(name=name, capacity=capacity, is_active=is_active)
        return await add_resource(session, room)


async def get_resource(session, resource_id):
    room = await resources.get(session, resource_id)
    if room is None:
        raise NotFound("Переговорка не найдена")
    return room


async def list_resources(session, active, limit, offset, equipment=None):
    limit = min(limit, 100)
    rooms, total = await resources.page(session, active, limit, offset, equipment)
    return {"data": rooms, "pagination": Pagination(
        limit=limit, offset=offset, total=total, has_more=offset + limit < total
    )}


async def availability(session, resource_id, day, calendar):
    working, _ = await calendar.working_day(day)
    room = await get_resource(session, resource_id)
    result = Availability(resource_id=resource_id, date=day, slots=[])
    if not room.is_active or not working:
        return result
    if day == day.max:
        raise InvalidBooking("date", "Дата выходит за допустимые границы")
    cursor = datetime.combine(day, time.min, MOSCOW)
    end = cursor + timedelta(days=1)
    intervals = await bookings.intervals(session, resource_id, cursor, end)
    for start, finish in intervals:
        if start > cursor:
            result.slots.append(Slot(starts_at=cursor, ends_at=start))
        cursor = max(cursor, finish)
    if cursor < end:
        result.slots.append(Slot(starts_at=cursor, ends_at=end))
    return result
