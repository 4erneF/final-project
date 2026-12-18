from datetime import datetime

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field

from app.dependencies import Session, require_admin
from app.services import resources

router = APIRouter(prefix="/resources", tags=["resources"])


class CreateResourceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    capacity: int = Field(ge=1, le=500)
    is_active: bool = True


class ResourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    capacity: int
    is_active: bool
    created_at: datetime


@router.post("", operation_id="createResource", status_code=201, dependencies=[Depends(require_admin)])
async def create_resource(
    data: CreateResourceRequest, session: Session, response: Response,
) -> ResourceResponse:
    room = await resources.create_resource(session, data.name, data.capacity, data.is_active)
    response.headers["Location"] = f"/api/v1/resources/{room.id}"
    return ResourceResponse.model_validate(room)
