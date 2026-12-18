from datetime import datetime, timedelta, timezone
from hashlib import sha256

from sqlalchemy.exc import IntegrityError

from app.errors import Conflict, Forbidden, InvalidBooking, InvalidRequest, NotFound
from app.models import Booking, BookingRequest
from app.repositories import bookings as repo
from app.repositories.resources import lock_resource
from app.schemas import BookingList, BookingResponse, Pagination

MOSCOW = timezone(timedelta(hours=3))


def validate_time(data, working):
    start = data.starts_at.astimezone(MOSCOW)
    if start <= datetime.now(MOSCOW):
        raise InvalidBooking("starts_at", "Время начала должно быть в будущем")
    if start.minute % 15 or start.second or start.microsecond:
        raise InvalidBooking("starts_at", "Начало должно быть кратно 15 минутам")
    if not timedelta(minutes=15) <= data.ends_at - start <= timedelta(hours=8):
        raise InvalidBooking("ends_at", "Длительность от 15 минут до 8 часов")
    if not working:
        raise InvalidBooking("starts_at", "Нерабочий день", "NON_WORKING_DAY")


async def create(session, user_id, key, data, calendar):
    # Не держим блокировки базы, пока внешний сервис отвечает.
    working, stale = await calendar.working_day(data.starts_at.astimezone(MOSCOW).date())
    digest = sha256(data.model_dump_json().encode()).hexdigest()
    async with session.begin():
        # Сначала пользователь (лимит и ключ), затем комната (интервал).
        await repo.lock_user(session, user_id)
        saved = await repo.previous(session, user_id, key)
        if saved:
            if saved.request_hash != digest:
                raise Conflict("IDEMPOTENCY_MISMATCH", "Ключ использован с другими данными")
            return BookingResponse.model_validate(saved.response)

        room = await lock_resource(session, data.resource_id)
        if room is None:
            raise NotFound("Переговорка не найдена")
        if not room.is_active:
            raise Conflict("RESOURCE_INACTIVE", "Переговорка недоступна")
        validate_time(data, working)
        await repo.expire(session, datetime.now(MOSCOW))
        if await repo.occupied(session, room.id, data.starts_at, data.ends_at):
            raise Conflict("SLOT_TAKEN", "Время уже занято")
        if await repo.active_count(session, user_id) >= 5:
            raise Conflict("BOOKING_LIMIT_REACHED", "Уже есть пять активных броней")

        booking = Booking(user_id=user_id, calendar_data_stale=stale, **data.model_dump())
        try:
            await repo.save(session, booking)
        except IntegrityError as exc:
            if getattr(exc.orig, "sqlstate", None) == "23P01":
                raise Conflict("SLOT_TAKEN", "Время уже занято") from exc
            raise
        result = BookingResponse.model_validate(booking)
        await repo.save(session, BookingRequest(
            user_id=user_id, key=key, request_hash=digest, response=result.model_dump(mode="json")
        ))
        return result


async def owned(session, user_id, booking_id, lock=False):
    booking = await repo.get(session, booking_id, lock=lock)
    if booking is None:
        raise NotFound("Бронь не найдена")
    if booking.user_id != user_id:
        raise Forbidden("Доступ только владельцу брони")
    return booking


async def change_status(session, user_id, booking_id, target):
    async with session.begin():
        booking = await owned(session, user_id, booking_id, lock=True)
        allowed = {"pending": {"confirmed", "cancelled"}, "confirmed": {"cancelled"}}
        expired = (booking.status == "pending" and
                   datetime.now(MOSCOW) >= booking.created_at + timedelta(minutes=15))
        if expired or target not in allowed.get(booking.status, set()):
            raise Conflict("INVALID_STATE", "Изменить статус брони нельзя")
        booking.status = target
        return booking


async def list_bookings(session, user_id, resource_id, status, since, until, sort, limit, offset):
    if sort not in ("starts_at", "-starts_at", "created_at", "-created_at"):
        raise InvalidRequest("Недопустимое поле сортировки")
    limit = min(limit, 100)
    rows, total = await repo.page(session, user_id, resource_id, status, since, until,
                                  sort, limit, offset)
    return BookingList(data=rows, pagination=Pagination(
        total=total, offset=offset, limit=limit, has_more=offset + limit < total
    ))
