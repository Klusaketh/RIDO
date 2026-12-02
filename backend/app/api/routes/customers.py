from fastapi import APIRouter, Query, Response

from app.schemas.entities import CustomerCreate, CustomerOut, CustomerUpdate, PortalPassword, RentalOut
from app.services import auth_service, fleet_service, rental_service

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("", response_model=list[CustomerOut])
def list_customers(q: str | None = Query(default=None, max_length=60)):
    return fleet_service.list_customers(q)


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: int):
    return fleet_service.get_customer(customer_id)


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(body: CustomerCreate):
    return fleet_service.create_customer(body)


@router.patch("/{customer_id}", response_model=CustomerOut)
def update_customer(customer_id: int, body: CustomerUpdate):
    return fleet_service.update_customer(customer_id, body)


@router.delete("/{customer_id}", status_code=204)
def delete_customer(customer_id: int):
    fleet_service.delete_customer(customer_id)
    return Response(status_code=204)


@router.post("/{customer_id}/portal-access", status_code=204)
def portal_access(customer_id: int, body: PortalPassword):
    """Give an existing customer a portal login, or reset their password."""
    auth_service.set_customer_password(customer_id, body.password)
    return Response(status_code=204)


@router.get("/{customer_id}/rentals", response_model=list[RentalOut])
def rental_history(customer_id: int):
    return rental_service.customer_history(customer_id)
