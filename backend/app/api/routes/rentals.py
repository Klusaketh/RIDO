from datetime import date
from fastapi import APIRouter, Depends, Query
from ...core.database import get_db
from ...core.errors import AppError, NotFound
from ...middleware.dependencies import get_current_admin
from ...repositories import rental_repository as repo, vehicle_repository as vrepo
from ...schemas.models import RentalCreate, ReturnIn
from ...services import rental_service, billing_service, availability_service as avail

router = APIRouter(prefix="/api/rentals", tags=["rentals"], dependencies=[Depends(get_current_admin)])


@router.get("")
def list_rentals(status: str | None = None, customer_id: int | None = None, vehicle_id: int | None = None,
                 c=Depends(get_db)):
    repo.sync_statuses(c)
    return repo.list_rentals(c, status=status, customer_id=customer_id, vehicle_id=vehicle_id)


@router.get("/quote")
def quote(vehicle_id: int, date_from: date = Query(..., alias="from"), date_to: date = Query(..., alias="to"), c=Depends(get_db)):
    """Server-side cost preview and availability check for the booking form."""
    v = vrepo.get(c, vehicle_id)
    if not v:
        raise NotFound("Vehicle")
    if date_to < date_from:
        raise AppError("Return date must be on or after the rental date", 422, "validation_error")
    q = rental_service.quote(float(v["rental_rate"]), date_from, date_to)
    reason = avail.conflict_reason(c, vehicle_id, date_from, date_to)
    return {**q, "vehicle": f"{v['brand']} {v['model']}", "available": reason is None, "reason": reason}


@router.post("", status_code=201)
def create_rental(body: RentalCreate, c=Depends(get_db)):
    return rental_service.create_rental(c, body.customer_id, body.vehicle_id, body.rental_date, body.return_date)


@router.get("/{rental_id}")
def get_rental(rental_id: int, c=Depends(get_db)):
    r = repo.get(c, rental_id)
    if not r:
        raise NotFound("Rental")
    return r


@router.post("/{rental_id}/return")
def return_rental(rental_id: int, body: ReturnIn | None = None, c=Depends(get_db)):
    body = body or ReturnIn()
    return rental_service.return_vehicle(c, rental_id, body.actual_return_date, body.damage_reported, body.damage_notes)


@router.post("/{rental_id}/cancel")
def cancel_rental(rental_id: int, c=Depends(get_db)):
    return rental_service.cancel_rental(c, rental_id)


@router.get("/{rental_id}/invoice")
def get_invoice(rental_id: int, c=Depends(get_db)):
    return billing_service.invoice(c, rental_id)
