from app.errors import Conflict, NotFound
from app.repositories import equipment, resources
from app.services.resources import get_resource


async def list_equipment(session, resource_id):
    await get_resource(session, resource_id)
    return await equipment.for_room(session, resource_id)


async def add(session, resource_id, kind):
    async with session.begin():
        if await resources.lock_resource(session, resource_id) is None:
            raise NotFound("Переговорка не найдена")
        if await equipment.get(session, resource_id, kind):
            raise Conflict("EQUIPMENT_EXISTS", "Такое оборудование уже есть в переговорке")
        return await equipment.add(session, resource_id, kind)


async def remove(session, resource_id, kind):
    async with session.begin():
        # Создание брони блокирует ту же строку переговорки.
        if await resources.lock_resource(session, resource_id) is None:
            raise NotFound("Переговорка не найдена")
        item = await equipment.get(session, resource_id, kind)
        if item is None:
            raise NotFound("Оборудование не найдено")
        if await equipment.has_bookings(session, resource_id):
            raise Conflict("EQUIPMENT_IN_USE", "У переговорки есть действующие брони")
        await equipment.remove(session, item)
