from fastapi import APIRouter, Depends, Response

from app.dependencies import CurrentUser, Session, require_admin
from app.routers.resources import ResourceId
from app.schemas import EquipmentCreate, EquipmentKind, EquipmentResponse
from app.services import equipment

router = APIRouter(prefix="/resources/{resource_id}/equipment", tags=["equipment"])


@router.get("", operation_id="listEquipment")
async def list_equipment(
    resource_id: ResourceId, session: Session, user: CurrentUser,
) -> list[EquipmentResponse]:
    return await equipment.list_equipment(session, resource_id)


@router.post("", operation_id="addEquipment", status_code=201, dependencies=[Depends(require_admin)])
async def add_equipment(
    resource_id: ResourceId, data: EquipmentCreate, session: Session,
) -> EquipmentResponse:
    return await equipment.add(session, resource_id, data.kind)


@router.delete("/{kind}", operation_id="removeEquipment", status_code=204,
               dependencies=[Depends(require_admin)])
async def remove_equipment(resource_id: ResourceId, kind: EquipmentKind, session: Session):
    await equipment.remove(session, resource_id, kind)
    return Response(status_code=204)
