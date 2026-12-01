from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.exc import IntegrityError
from ...core.database import get_db
from ...core.db_errors import translate
from ...core.errors import NotFound, AppError
from ...middleware.dependencies import get_current_admin
from ...repositories import vehicle_repository as repo, maintenance_repository as mrepo, rental_repository as rrepo
from ...schemas.models import VehicleIn, VehicleUpdate, RateIn
from ...services import availability_service as avail

router = APIRouter(prefix="/api/vehicles", tags=["vehicles"], dependencies=[Depends(get_current_admin)])


@router.get("")
def list_vehicles(q: str | None = None, type: str | None = None, transmission: str | None = None,
                  status: str | None = None, min_seats: int | None = None, max_price: float | None = None,
                  date_from: date | None = Query(None, alias="from"), date_to: date | None = Query(None, alias="to"),
                  c=Depends(get_db)):
    if bool(date_from) != bool(date_to):
        raise AppError("Provide both 'from' and 'to' dates", 422, "validation_error")
    if date_from and date_to and date_to < date_from:
        raise AppError("'to' must be on or after 'from'", 422, "validation_error")
    return repo.list_vehicles(c, q=q, type=type, transmission=transmission, status=status, min_seats=min_seats,
                              max_price=max_price, d_from=date_from, d_to=date_to)


@router.post("", status_code=201)
def create_vehicle(body: VehicleIn, c=Depends(get_db)):
    try:
        with c.begin_nested():
            created = repo.insert(c, body.model_dump())
    except IntegrityError as e:
        raise translate(e, "vehicle")
    return repo.get(c, created["vehicle_id"])


@router.get("/{vehicle_id}")
def get_vehicle(vehicle_id: int, c=Depends(get_db)):
    v = repo.get(c, vehicle_id)
    if not v:
        raise NotFound("Vehicle")
    v["maintenance_history"] = mrepo.list_records(c, vehicle_id=vehicle_id)
    v["recent_rentals"] = rrepo.list_rentals(c, vehicle_id=vehicle_id, limit=10)
    return v


@router.put("/{vehicle_id}")
def update_vehicle(vehicle_id: int, body: VehicleUpdate, c=Depends(get_db)):
    if not repo.get(c, vehicle_id):
        raise NotFound("Vehicle")
    try:
        with c.begin_nested():
            repo.update(c, vehicle_id, body.model_dump(exclude_unset=True))
    except IntegrityError as e:
        raise translate(e, "vehicle")
    return repo.get(c, vehicle_id)


@router.post("/{vehicle_id}/rate")
def apply_rate(vehicle_id: int, body: RateIn, c=Depends(get_db)):
    """Admin-confirmed price change (used to accept an AI pricing suggestion)."""
    if not repo.get(c, vehicle_id):
        raise NotFound("Vehicle")
    repo.update(c, vehicle_id, {"rental_rate": body.rental_rate})
    return repo.get(c, vehicle_id)


@router.delete("/{vehicle_id}", status_code=204)
def delete_vehicle(vehicle_id: int, c=Depends(get_db)):
    if not repo.get(c, vehicle_id):
        raise NotFound("Vehicle")
    try:
        with c.begin_nested():
            repo.delete(c, vehicle_id)
    except IntegrityError as e:
        raise translate(e, "vehicle")


@router.get("/{vehicle_id}/availability")
def availability(vehicle_id: int, date_from: date = Query(..., alias="from"), date_to: date = Query(..., alias="to"),
                 c=Depends(get_db)):
    if not repo.get(c, vehicle_id):
        raise NotFound("Vehicle")
    if date_to < date_from:
        raise AppError("'to' must be on or after 'from'", 422, "validation_error")
    return avail.check_availability(c, vehicle_id, date_from, date_to)
