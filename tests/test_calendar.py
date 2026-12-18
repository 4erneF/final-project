import asyncio
from datetime import date

import httpx
import pytest

from app.calendar_client import WorkCalendar

pytestmark = pytest.mark.asyncio
SATURDAY = date(2030, 1, 5)


async def test_working_saturday_cached_for_concurrent_calls():
    calls = []

    async def handler(request):
        calls.append(request.url.path)
        await asyncio.sleep(0)
        return httpx.Response(200, text="0")

    async with httpx.AsyncClient(
        base_url="http://calendar", transport=httpx.MockTransport(handler)
    ) as client:
        calendar = WorkCalendar(client)
        results = await asyncio.gather(*(calendar.working_day(SATURDAY) for _ in range(5)))
        assert results == [(True, False)] * 5
        assert calls == ["/20300105"]


@pytest.mark.parametrize("status,body", [(404, ""), (200, "100"), (200, "unexpected")])
async def test_fallback_is_not_cached_or_retried(status, body):
    replies = iter([httpx.Response(status, text=body), httpx.Response(200, text="0")])
    transport = httpx.MockTransport(lambda request: next(replies))
    async with httpx.AsyncClient(base_url="http://calendar", transport=transport) as client:
        calendar = WorkCalendar(client)
        assert await calendar.working_day(SATURDAY) == (False, True)
        assert await calendar.working_day(SATURDAY) == (True, False)


async def test_retry_after_connection_error_and_server_error():
    attempts = 0

    def handler(request):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise httpx.ConnectError("unavailable")
        if attempts == 2:
            return httpx.Response(503)
        return httpx.Response(200, text="1")

    async with httpx.AsyncClient(
        base_url="http://calendar", transport=httpx.MockTransport(handler)
    ) as client:
        calendar = WorkCalendar(client)
        assert await calendar.working_day(date(2030, 1, 7)) == (False, False)
        assert attempts == 3
