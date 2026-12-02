from fastapi import APIRouter, Query

from app.schemas.common import RentalStatus
from app.schemas.entities import QuoteRequest, RentalCreate, RentalCreatedOut, RentalOut, ReturnOut, ReturnRequest
from app.services import billing_service, rental_service

router = APIRouter(prefix="/rentals", tags=["rentals"])


@router.get("", response_model=list[RentalOut])
def list_rentals(status: RentalStatus | None = None, customer_id: int | None = None,
                 vehicle_id: int | None = None, limit: int = Query(default=500, ge=1, le=2000)):
    return rental_service.list_rentals(status, customer_id, vehicle_id, limit)


@router.post("/quote")
def quote(body: QuoteRequest):
    """Live price + availability preview for the booking wizard (no write)."""
    return rental_service.quote(body.vehicle_id, body.rental_date, body.return_date)


@router.post("", response_model=RentalCreatedOut, status_code=201)
def create_rental(body: RentalCreate):
    return rental_service.create_booking(body)


@router.get("/{rental_id}", response_model=RentalOut)
def get_rental(rental_id: int):
    return rental_service.get_rental(rental_id)


@router.post("/{rental_id}/start", response_model=RentalOut)
def start_rental(rental_id: int):
    return rental_service.start_rental(rental_id)


@router.post("/{rental_id}/return", response_model=ReturnOut)
def return_vehicle(rental_id: int, body: ReturnRequest | None = None):
    return rental_service.return_vehicle(rental_id, body or ReturnRequest())


@router.post("/{rental_id}/cancel")
def cancel_rental(rental_id: int):
    out = rental_service.cancel(rental_id)
    return {"rental": RentalOut.model_validate(out["rental"]), "payments_refunded": out["payments_refunded"]}


@router.get("/{rental_id}/invoice")
def invoice(rental_id: int):
    return billing_service.invoice(rental_id)
