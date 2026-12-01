from fastapi import APIRouter, Depends
from ...core.database import get_db
from ...middleware.dependencies import get_current_admin
from ...repositories import payment_repository as repo
from ...schemas.models import PaymentIn
from ...services import billing_service

router = APIRouter(prefix="/api/payments", tags=["payments"], dependencies=[Depends(get_current_admin)])


@router.get("")
def list_payments(rental_id: int | None = None, c=Depends(get_db)):
    return repo.list_payments(c, rental_id=rental_id)


@router.post("", status_code=201)
def create_payment(body: PaymentIn, c=Depends(get_db)):
    return billing_service.record_payment(c, body.rental_id, body.amount, body.payment_method, body.payment_date)
