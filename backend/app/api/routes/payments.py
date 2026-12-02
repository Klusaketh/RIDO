from fastapi import APIRouter

from app.schemas.common import PaymentMethod
from app.schemas.entities import PaymentCreate, PaymentOut
from app.services import billing_service

router = APIRouter(prefix="/payments", tags=["payments"])


@router.get("", response_model=list[PaymentOut])
def list_payments(rental_id: int | None = None, method: PaymentMethod | None = None):
    return billing_service.list_payments(rental_id, method)


@router.post("", response_model=PaymentOut, status_code=201)
def record_payment(body: PaymentCreate):
    """Records a SIMULATED payment against a rental. No real gateway is contacted."""
    return billing_service.record_payment(body)
