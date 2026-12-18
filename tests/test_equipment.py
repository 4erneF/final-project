from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import engine, get_session
from app.main import app
from app.models import Booking, Resource, User

pytestmark = pytest.mark.asyncio


async def login(client, name):
    response = await client.post("/auth/token", json={"username": name, "password": name + "-secret"})
    assert response.status_code == 200
    client.headers["Authorization"] = "Bearer " + response.json()["access_token"]


@pytest_asyncio.fixture
async def room():
    async with engine.connect() as conn:
        transaction = await conn.begin()

        async def test_session():
            async with AsyncSession(conn, join_transaction_mode="create_savepoint",
                                    expire_on_commit=False) as session:
                yield session

        app.dependency_overrides[get_session] = test_session
        try:
            room_id = await conn.scalar(Resource.__table__.insert().values(
                name="Тест оборудования", capacity=4
            ).returning(Resource.id))
            async with AsyncClient(transport=ASGITransport(app=app),
                                   base_url="http://test/api/v1") as client:
                await login(client, "admin")
                yield client, room_id, f"/resources/{room_id}/equipment", conn
        finally:
            app.dependency_overrides.pop(get_session)
            await transaction.rollback()
    await engine.dispose()


async def test_equipment_lifecycle(room):
    client, room_id, url, _ = room
    created = await client.post(url, json={"kind": "board"})
    assert created.status_code == 201
    assert created.json() == {"resource_id": room_id, "kind": "board"}
    assert (await client.get(url)).json() == [created.json()]
    assert (await client.delete(url + "/board")).status_code == 204
    assert (await client.get(url)).json() == []


async def test_duplicate_equipment(room):
    client, _, url, _ = room
    assert (await client.post(url, json={"kind": "video"})).status_code == 201
    duplicate = await client.post(url, json={"kind": "video"})
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "EQUIPMENT_EXISTS"


async def test_equipment_permissions(room):
    client, _, url, _ = room
    await login(client, "alice")
    assert (await client.get(url)).status_code == 200
    assert (await client.post(url, json={"kind": "board"})).status_code == 403
    assert (await client.delete(url + "/board")).status_code == 403
    client.headers.pop("Authorization")
    assert (await client.get(url)).status_code == 401


async def test_equipment_filter(room):
    client, room_id, url, _ = room
    params = {"equipment": "projector", "is_active": True}
    before = (await client.get("/resources", params=params)).json()["pagination"]["total"]
    assert (await client.post(url, json={"kind": "projector"})).status_code == 201
    params["offset"] = before
    result = (await client.get("/resources", params=params)).json()
    assert result["pagination"]["total"] == before + 1
    assert [row["id"] for row in result["data"]] == [room_id]


async def test_invalid_equipment(room):
    client, _, url, _ = room
    assert (await client.post(url, json={"kind": "unknown"})).status_code == 422
    assert (await client.delete(url + "/board")).status_code == 404


@pytest.mark.parametrize("status", ["pending", "confirmed"])
async def test_cannot_remove_equipment_until_booking_cancelled(room, status):
    client, room_id, url, conn = room
    assert (await client.post(url, json={"kind": "board"})).status_code == 201
    start = datetime.now(timezone.utc) + timedelta(days=1)
    user_id = await conn.scalar(select(User.id).where(User.username == "admin"))
    booking_id = await conn.scalar(Booking.__table__.insert().values(
        resource_id=room_id, user_id=user_id, status=status,
        starts_at=start, ends_at=start + timedelta(hours=1),
    ).returning(Booking.id))
    conflict = await client.delete(url + "/board")
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "EQUIPMENT_IN_USE"
    assert (await client.post(f"/bookings/{booking_id}/cancel")).status_code == 200
    assert (await client.delete(url + "/board")).status_code == 204
