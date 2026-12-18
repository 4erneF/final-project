from datetime import datetime, timedelta, timezone

import jwt
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.db import engine
from app.main import app

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test/api/v1") as http:
        yield http
    await engine.dispose()


@pytest.mark.parametrize("username", ["alice", "bob", "admin"])
async def test_login(client, username):
    data = {"username": username, "password": f"{username}-secret"}
    result = await client.post("/auth/token", json=data)
    assert result.status_code == 200
    assert result.json()["token_type"] == "bearer"
    assert result.json()["access_token"]


@pytest.mark.parametrize("username", ["alice", "unknown"])
async def test_invalid_credentials(client, username):
    data = {"username": username, "password": "wrong-password"}
    result = await client.post("/auth/token", json=data)
    assert result.status_code == 401
    assert result.json()["error"]["message"] == "Неверный логин или пароль"
    assert data["password"] not in result.text


async def test_empty_password(client):
    result = await client.post("/auth/token", json={"username": "alice", "password": ""})
    assert result.status_code == 422
    assert result.json()["error"]["details"][0]["field"] == "password"


@pytest.mark.parametrize("token", [None, "invalid", "expired", "forged"])
async def test_reject_invalid_token(client, token):
    if token in ("expired", "forged"):
        now = datetime.now(timezone.utc)
        claims = {"sub": "3", "iat": now - timedelta(hours=2),
                  "exp": now + timedelta(hours=-1 if token == "expired" else 1)}
        key = settings.jwt_secret.get_secret_value() if token == "expired" else "x" * 32
        token = jwt.encode(claims, key, algorithm="HS256")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    result = await client.post("/resources", json={"name": "A", "capacity": 4}, headers=headers)
    assert result.status_code == 401
    assert result.json()["error"]["code"] == "UNAUTHORIZED"
