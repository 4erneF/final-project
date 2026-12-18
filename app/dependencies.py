from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.errors import Forbidden, Unauthorized
from app.models import User
from app.services.auth import authenticate

Session = Annotated[AsyncSession, Depends(get_session)]
bearer = HTTPBearer(auto_error=False, scheme_name="bearerAuth")


async def current_user(
    session: Session,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise Unauthorized("Требуется токен доступа")
    return await authenticate(session, credentials.credentials)


CurrentUser = Annotated[User, Depends(current_user)]


async def require_admin(user: CurrentUser) -> User:
    if not user.is_admin:
        raise Forbidden("Создавать переговорки может только администратор")
    return user
