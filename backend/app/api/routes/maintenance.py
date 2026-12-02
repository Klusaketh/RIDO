from fastapi import APIRouter, Response

from app.schemas.common import MaintenanceStatus
from app.schemas.entities import MaintenanceCreate, MaintenanceOut, MaintenanceUpdate
from app.services import fleet_service

router = APIRouter(prefix="/maintenance", tags=["maintenance"])


@router.get("", response_model=list[MaintenanceOut])
def list_maintenance(vehicle_id: int | None = None, status: MaintenanceStatus | None = None):
    return fleet_service.list_maintenance(vehicle_id, status)


@router.post("", response_model=MaintenanceOut, status_code=201)
def create_maintenance(body: MaintenanceCreate):
    return fleet_service.create_maintenance(body)


@router.patch("/{maintenance_id}", response_model=MaintenanceOut)
def update_maintenance(maintenance_id: int, body: MaintenanceUpdate):
    return fleet_service.update_maintenance(maintenance_id, body)


@router.delete("/{maintenance_id}", status_code=204)
def delete_maintenance(maintenance_id: int):
    fleet_service.delete_maintenance(maintenance_id)
    return Response(status_code=204)
