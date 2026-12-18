from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response
from pydantic import BaseModel, ConfigDict, Field

from app.dependencies import Calendar, CurrentUser, Session, require_admin
from app.schemas import Availability, EquipmentKind, Pagination
from app.services import resources

router = APIRouter(prefix="/resources", tags=["resources"])
ResourceId = Annotated[int, Path(gt=0, le=2**63 - 1)]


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


class ResourceList(BaseModel):
    data: list[ResourceResponse]
    pagination: Pagination


@router.get("", operation_id="listResources")
async def list_resources(
    session: Session, user: CurrentUser, is_active: bool | None = None,
    equipment: EquipmentKind | None = None,
    limit: int = Query(20, ge=1), offset: int = Query(0, ge=0, le=2**63 - 1),
) -> ResourceList:
    return await resources.list_resources(session, is_active, limit, offset, equipment)


@router.get("/{resource_id}", operation_id="getResource")
async def get_resource(resource_id: ResourceId, session: Session, user: CurrentUser) -> ResourceResponse:
    return await resources.get_resource(session, resource_id)


@router.get("/{resource_id}/availability", operation_id="getResourceAvailability")
async def availability(
    resource_id: ResourceId, session: Session, user: CurrentUser,
    calendar: Calendar, day: date = Query(alias="date"),
) -> Availability:
    return await resources.availability(session, resource_id, day, calendar)
