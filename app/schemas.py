from datetime import date, datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

BookingStatus = Literal["pending", "confirmed", "cancelled"]


class CreateBookingRequest(BaseModel):
    resource_id: int = Field(gt=0, le=2**63 - 1)
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    comment: str | None = Field(default=None, max_length=500)


class BookingResponse(CreateBookingRequest):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    status: BookingStatus
    created_at: datetime
    calendar_data_stale: bool


class Pagination(BaseModel):
    total: int
    limit: int
    offset: int
    has_more: bool


class BookingList(BaseModel):
    data: list[BookingResponse]
    pagination: Pagination


class Slot(BaseModel):
    starts_at: datetime
    ends_at: datetime


class Availability(BaseModel):
    resource_id: int
    date: date
    slots: list[Slot]


EquipmentKind = Literal["projector", "board", "video"]


class EquipmentCreate(BaseModel):
    kind: EquipmentKind


class EquipmentResponse(EquipmentCreate):
    model_config = ConfigDict(from_attributes=True)
    resource_id: int
