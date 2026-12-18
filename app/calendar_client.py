import asyncio
from datetime import date
from random import uniform
from weakref import WeakValueDictionary

import httpx


class WorkCalendar:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client
        self.cache: dict[date, bool] = {}
        self.locks = WeakValueDictionary()

    async def working_day(self, day: date) -> tuple[bool, bool]:
        """Возвращает признак рабочего дня и признак запасного расчёта."""
        lock = self.locks.setdefault(day, asyncio.Lock())
        async with lock:
            if day in self.cache:
                return self.cache[day], False
            result = await self._fetch(day)
            if result is None:
                return day.weekday() < 5, True
            self.cache[day] = result
            return result, False

    async def _fetch(self, day: date) -> bool | None:
        for attempt in range(3):
            try:
                response = await self.client.get(day.strftime("%Y%m%d"))
            except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError):
                pass
            except httpx.RequestError:
                return None
            else:
                if response.status_code == 200:
                    return {"0": True, "1": False}.get(response.text.strip())
                if not response.is_server_error:
                    return None
            if attempt < 2:
                await asyncio.sleep(0.1 * 2**attempt + uniform(0, 0.05))
        return None
