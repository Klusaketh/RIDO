from datetime import date

from fastapi import APIRouter, Query, Response

from app.schemas.common import VehicleStatus, VehicleType
from app.schemas.entities import AvailabilityOut, RateUpdate, VehicleCreate, VehicleOut, VehicleUpdate
from app.services import availability_service, fleet_service

router = APIRouter(prefix="/vehicles", tags=["vehicles"])


@router.get("", response_model=list[VehicleOut])
def list_vehicles(type: VehicleType | None = None, status: VehicleStatus | None = None,
                  q: str | None = Query(default=None, max_length=60),
                  start: date | None = Query(default=None, alias="from"),
                  end: date | None = Query(default=None, alias="to")):
    """With from/to, returns only vehicles that are genuinely free for that whole period."""
    return fleet_service.list_vehicles(type=type, status=status, q=q, start=start, end=end)


@router.get("/{vehicle_id}", response_model=VehicleOut)
def get_vehicle(vehicle_id: int):
    return fleet_service.get_vehicle(vehicle_id)


@router.post("", response_model=VehicleOut, status_code=201)
def create_vehicle(body: VehicleCreate):
    return fleet_service.create_vehicle(body)


@router.patch("/{vehicle_id}", response_model=VehicleOut)
def update_vehicle(vehicle_id: int, body: VehicleUpdate):
    return fleet_service.update_vehicle(vehicle_id, body)


@router.delete("/{vehicle_id}", status_code=204)
def delete_vehicle(vehicle_id: int):
    fleet_service.delete_vehicle(vehicle_id)
    return Response(status_code=204)


@router.get("/{vehicle_id}/availability", response_model=AvailabilityOut)
def availability(vehicle_id: int, start: date = Query(alias="from"), end: date = Query(alias="to")):
    if end < start:
        start, end = end, start
    return availability_service.check(vehicle_id, start, end)


@router.post("/{vehicle_id}/rate")
def apply_rate(vehicle_id: int, body: RateUpdate):
    """Admin-approved price change (e.g. accepting an AI pricing suggestion)."""
    return fleet_service.apply_rate(vehicle_id, body.rental_rate, body.confirm)
