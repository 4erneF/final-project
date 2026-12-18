from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Path, Query, Response
from pydantic import AwareDatetime

from app.dependencies import Calendar, CurrentUser, Session
from app.errors import InvalidRequest
from app.schemas import BookingList, BookingResponse, BookingStatus, CreateBookingRequest
from app.services import bookings

router = APIRouter(prefix="/bookings", tags=["bookings"])
BookingId = Annotated[int, Path(gt=0, le=2**63 - 1)]


@router.post("", operation_id="createBooking", status_code=201)
async def create_booking(
    data: CreateBookingRequest, session: Session, user: CurrentUser, calendar: Calendar, response: Response,
    key: UUID | None = Header(None, alias="Idempotency-Key"),
    legacy_key: UUID | None = Header(None, alias="X-Idempotency-Key"),
) -> BookingResponse:
    if key is None and legacy_key is None:
        raise InvalidRequest("Укажите Idempotency-Key")
    if key and legacy_key and key != legacy_key:
        raise InvalidRequest("Переданы разные ключи идемпотентности")
    result = await bookings.create(session, user.id, key or legacy_key, data, calendar)
    response.headers["Location"] = f"/api/v1/bookings/{result.id}"
    return result


@router.get("", operation_id="listBookings")
async def list_bookings(
    session: Session, user: CurrentUser,
    resource_id: int | None = Query(None, gt=0, le=2**63 - 1),
    status: BookingStatus | None = None,
    since: AwareDatetime | None = Query(None, alias="from"),
    until: AwareDatetime | None = Query(None, alias="to"),
    sort: str = "starts_at", limit: int = Query(20, ge=1), offset: int = Query(0, ge=0, le=2**63 - 1),
) -> BookingList:
    return await bookings.list_bookings(session, user.id, resource_id, status, since, until,
                                         sort, limit, offset)


@router.get("/{booking_id}", operation_id="getBooking")
async def get_booking(booking_id: BookingId, session: Session, user: CurrentUser) -> BookingResponse:
    return await bookings.owned(session, user.id, booking_id)


@router.post("/{booking_id}/confirm", operation_id="confirmBooking")
async def confirm(booking_id: BookingId, session: Session, user: CurrentUser) -> BookingResponse:
    return await bookings.change_status(session, user.id, booking_id, "confirmed")


@router.post("/{booking_id}/cancel", operation_id="cancelBooking")
async def cancel(booking_id: BookingId, session: Session, user: CurrentUser) -> BookingResponse:
    return await bookings.change_status(session, user.id, booking_id, "cancelled")
