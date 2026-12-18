"""Запуск на учебной базе после alembic upgrade head."""
import asyncio
from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import Settings
from app.models import Booking, Resource, User
from app.repositories.bookings import expire
from app.repositories.resources import lock_resource


@pytest_asyncio.fixture
async def room_session():
    engine = create_async_engine(Settings().database_dsn())
    try:
        async with async_sessionmaker(engine)() as session:
            user_id = await session.scalar(select(User.id).where(User.username == "alice"))
            room = Resource(name="Тестовая", capacity=4)
            session.add(room)
            await session.flush()
            yield session, room.id, user_id
            # При закрытии сессии все тестовые записи откатываются.
    finally:
        await engine.dispose()


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["pending", "confirmed"])
async def test_active_booking_blocks_overlap(room_session, status):
    session, room_id, user_id = room_session
    start = datetime(2030, 1, 15, 10, tzinfo=timezone.utc)
    end = start + timedelta(hours=1)
    session.add(Booking(resource_id=room_id, user_id=user_id, starts_at=start,
                        ends_at=end, status=status))
    await session.flush()
    session.add(Booking(resource_id=room_id, user_id=user_id,
                        starts_at=start + timedelta(minutes=30), ends_at=end))
    with pytest.raises(IntegrityError) as error:
        await session.flush()
    assert error.value.orig.sqlstate == "23P01"


@pytest.mark.asyncio
async def test_adjacent_booking_and_reuse_after_cancel(room_session):
    session, room_id, user_id = room_session
    start = datetime(2030, 1, 15, 10, tzinfo=timezone.utc)
    hour = timedelta(hours=1)
    first = Booking(resource_id=room_id, user_id=user_id, starts_at=start, ends_at=start + hour)
    session.add(first)
    await session.flush()
    session.add(Booking(resource_id=room_id, user_id=user_id,
                        starts_at=start + hour, ends_at=start + 2 * hour))
    await session.flush()
    first.status = "cancelled"
    await session.flush()
    replacement = Booking(resource_id=room_id, user_id=user_id, starts_at=start, ends_at=start + hour)
    session.add(replacement)
    await session.flush()
    assert replacement.id != first.id


@pytest.mark.asyncio
async def test_two_users_compete_for_same_slot():
    engine = create_async_engine(Settings().database_dsn())
    sessions = async_sessionmaker(engine)
    start = datetime(2030, 1, 15, 10, tzinfo=timezone.utc)

    async def reserve(user_id):
        try:
            async with sessions.begin() as session:
                await lock_resource(session, room_id)
                session.add(Booking(resource_id=room_id, user_id=user_id,
                                    starts_at=start, ends_at=start + timedelta(hours=1)))
            return "created"
        except IntegrityError as error:
            assert error.orig.sqlstate == "23P01"
            return "conflict"

    try:
        async with sessions.begin() as session:
            ids = select(User.id).where(User.username.in_(["alice", "bob"]))
            alice, bob = (await session.scalars(ids.order_by(User.username))).all()
            room = Resource(name="Проверка конкуренции", capacity=4)
            session.add(room)
            await session.flush()
            room_id = room.id

        try:
            results = await asyncio.gather(reserve(alice), reserve(bob))
            assert sorted(results) == ["conflict", "created"]
        finally:
            async with sessions.begin() as session:
                await session.execute(delete(Booking).where(Booking.resource_id == room_id))
                await session.execute(delete(Resource).where(Resource.id == room_id))
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_expire_only_overdue_pending(room_session):
    session, room_id, user_id = room_session
    now = datetime.now(timezone.utc)
    rows = []
    for index, (age, status) in enumerate([(14, "pending"), (15, "pending"), (16, "confirmed")]):
        start = now + timedelta(hours=index + 1)
        rows.append(Booking(
            resource_id=room_id, user_id=user_id, status=status,
            created_at=now - timedelta(minutes=age),
            starts_at=start, ends_at=start + timedelta(hours=1),
        ))
    session.add_all(rows)
    await session.flush()
    await expire(session, now)
    statuses = await session.scalars(
        select(Booking.status).where(Booking.resource_id == room_id).order_by(Booking.starts_at)
    )
    assert statuses.all() == ["pending", "cancelled", "confirmed"]
