from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field, SecretStr

from app.dependencies import Session
from app.services.auth import login

router = APIRouter(tags=["auth"])


class TokenRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: SecretStr = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


@router.post("/auth/token", operation_id="issueToken")
async def issue_token(data: TokenRequest, session: Session) -> TokenResponse:
    token = await login(session, data.username, data.password.get_secret_value())
    return TokenResponse(access_token=token)
