import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone

import httpx
from fastapi import FastAPI
from sqlalchemy.exc import SQLAlchemyError

from app.calendar_client import WorkCalendar
from app.config import settings
from app.db import SessionLocal, engine
from app.handlers import register_handlers
from app.repositories.bookings import expire
from app.routers import auth, bookings, equipment, resources, system


async def cancel_expired():
    while True:
        try:
            async with SessionLocal.begin() as session:
                await expire(session, datetime.now(timezone.utc))
        except (SQLAlchemyError, OSError):
            logging.exception("Не удалось отменить просроченные брони")
        await asyncio.sleep(10)


@asynccontextmanager
async def lifespan(app):
    timeout = httpx.Timeout(2.0, connect=1.0, read=2.0)
    async with httpx.AsyncClient(
        base_url=str(settings.calendar_base_url), timeout=timeout, trust_env=False
    ) as client:
        app.state.calendar = WorkCalendar(client)
        task = asyncio.create_task(cancel_expired())
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
            await engine.dispose()


app = FastAPI(title="Meeting Room Booking API", version="1.0.0", lifespan=lifespan)
app.state.settings = settings
register_handlers(app)
for router in (system.router, auth.router, resources.router, equipment.router, bookings.router):
    app.include_router(router, prefix="/api/v1")
