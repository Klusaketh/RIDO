from datetime import date
from sqlalchemy.exc import IntegrityError
from ..core.errors import AppError, NotFound, Conflict
from ..core.db_errors import translate
from ..repositories import (customer_repository as crepo, vehicle_repository as vrepo,
                            rental_repository as rrepo, maintenance_repository as mrepo)
from . import availability_service as avail


def quote(rate: float, rental_date: date, return_date: date) -> dict:
    days = avail.rental_days(rental_date, return_date)
    return {"days": days, "rate": rate, "total_amount": round(rate * days, 2)}


def create_rental(c, customer_id: int, vehicle_id: int, rental_date: date, return_date: date) -> dict:
    today = date.today()
    if rental_date < today:
        raise AppError("Rental date cannot be in the past", 422, "validation_error")
    if return_date < rental_date:
        raise AppError("Return date must be on or after the rental date", 422, "validation_error")
    if not crepo.get(c, customer_id):
        raise NotFound("Customer")
    # Serialise concurrent bookings of the same vehicle: row lock + availability re-check inside the transaction.
    vehicle = vrepo.lock(c, vehicle_id)
    if not vehicle:
        raise NotFound("Vehicle")
    reason = avail.conflict_reason(c, vehicle_id, rental_date, return_date)
    if reason:
        raise Conflict(reason)
    q = quote(float(vehicle["rental_rate"]), rental_date, return_date)
    status = "ongoing" if rental_date <= today else "reserved"
    try:
        with c.begin_nested():  # savepoint; the DB exclusion constraint is the final safety net
            created = rrepo.insert(c, dict(customer_id=customer_id, vehicle_id=vehicle_id, rental_date=rental_date,
                                           return_date=return_date, total_amount=q["total_amount"], status=status))
    except IntegrityError as e:
        raise translate(e, "booking")
    vrepo.sync_status(c, vehicle_id)
    return rrepo.get(c, created["rental_id"])


def return_vehicle(c, rental_id: int, actual_return: date | None, damage_reported: bool, damage_notes: str | None) -> dict:
    rental = rrepo.lock(c, rental_id)
    if not rental:
        raise NotFound("Rental")
    if rental["status"] != "ongoing":
        raise AppError(f"Only ongoing rentals can be returned (current status: {rental['status']})", 409, "conflict")
    actual = actual_return or date.today()
    if actual < rental["rental_date"]:
        raise AppError("Return date cannot be before the rental start date", 422, "validation_error")
    vehicle = vrepo.get(c, rental["vehicle_id"])
    late_days = max((actual - rental["return_date"]).days, 0)
    late_fee = round(late_days * float(vehicle["rental_rate"]), 2)
    rrepo.mark_returned(c, rental_id, actual, late_fee, damage_reported, damage_notes if damage_reported else None)
    if damage_reported:
        mrepo.insert(c, dict(vehicle_id=rental["vehicle_id"], service_date=actual,
                             description=f"Damage reported on return (rental #{rental_id}): {damage_notes or 'inspection required'}",
                             cost=0, status="scheduled", issue_type="damage"))
    vrepo.sync_status(c, rental["vehicle_id"])
    return rrepo.get(c, rental_id)


def cancel_rental(c, rental_id: int) -> dict:
    rental = rrepo.lock(c, rental_id)
    if not rental:
        raise NotFound("Rental")
    if rental["status"] not in ("reserved", "ongoing"):
        raise AppError(f"Cannot cancel a {rental['status']} rental", 409, "conflict")
    rrepo.mark_cancelled(c, rental_id)
    vrepo.sync_status(c, rental["vehicle_id"])
    return rrepo.get(c, rental_id)
