from asyncio import to_thread
from datetime import datetime, timedelta, timezone
from secrets import token_hex

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.errors import Unauthorized
from app.models import User
from app.repositories import users

hasher = PasswordHasher()
# Для неизвестного логина тоже выполняем проверку Argon2.
dummy_hash = hasher.hash(token_hex(32))


async def login(session: AsyncSession, username: str, password: str) -> str:
    async with session.begin():
        user = await users.by_username(session, username)
        password_hash = user.password_hash if user else dummy_hash

    try:
        await to_thread(hasher.verify, password_hash, password)
    except VerificationError:
        raise Unauthorized("Неверный логин или пароль") from None
    if user is None:
        raise Unauthorized("Неверный логин или пароль")

    now = datetime.now(timezone.utc)
    claims = {"sub": str(user.id), "iat": now, "exp": now + timedelta(hours=1)}
    return jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm="HS256")


async def authenticate(session: AsyncSession, token: str) -> User:
    try:
        claims = jwt.decode(
            token, settings.jwt_secret.get_secret_value(), algorithms=["HS256"],
            options={"require": ["sub", "exp", "iat"]},
        )
        user_id = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise Unauthorized("Недействительный токен") from None

    async with session.begin():
        user = await users.by_id(session, user_id)
        if user is None:
            raise Unauthorized("Недействительный токен")
        return user
