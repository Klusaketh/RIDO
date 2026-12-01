from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError
from ...core.database import get_db
from ...core.db_errors import translate
from ...core.errors import NotFound
from ...middleware.dependencies import get_current_admin
from ...repositories import customer_repository as repo, rental_repository as rrepo
from ...schemas.models import CustomerIn, CustomerUpdate

router = APIRouter(prefix="/api/customers", tags=["customers"], dependencies=[Depends(get_current_admin)])


@router.get("")
def list_customers(q: str | None = None, c=Depends(get_db)):
    return repo.list_customers(c, q)


@router.post("", status_code=201)
def create_customer(body: CustomerIn, c=Depends(get_db)):
    try:
        with c.begin_nested():
            created = repo.insert(c, body.model_dump())
    except IntegrityError as e:
        raise translate(e, "customer")
    return repo.get(c, created["customer_id"])


@router.get("/{customer_id}")
def get_customer(customer_id: int, c=Depends(get_db)):
    cu = repo.get(c, customer_id)
    if not cu:
        raise NotFound("Customer")
    cu["rentals"] = rrepo.list_rentals(c, customer_id=customer_id)
    return cu


@router.get("/{customer_id}/rentals")
def customer_rentals(customer_id: int, c=Depends(get_db)):
    if not repo.get(c, customer_id):
        raise NotFound("Customer")
    return rrepo.list_rentals(c, customer_id=customer_id)


@router.put("/{customer_id}")
def update_customer(customer_id: int, body: CustomerUpdate, c=Depends(get_db)):
    if not repo.get(c, customer_id):
        raise NotFound("Customer")
    try:
        with c.begin_nested():
            repo.update(c, customer_id, body.model_dump(exclude_unset=True))
    except IntegrityError as e:
        raise translate(e, "customer")
    return repo.get(c, customer_id)


@router.delete("/{customer_id}", status_code=204)
def delete_customer(customer_id: int, c=Depends(get_db)):
    if not repo.get(c, customer_id):
        raise NotFound("Customer")
    try:
        with c.begin_nested():
            repo.delete(c, customer_id)
    except IntegrityError as e:
        raise translate(e, "customer")
