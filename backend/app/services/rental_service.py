"""Rental lifecycle: book -> (pickup) -> return | cancel. Every operation is ONE transaction."""
from datetime import date

from sqlalchemy.engine import Connection
from sqlalchemy.exc import IntegrityError

from app.core.config import today
from app.core.database import read_only, transaction
from app.core.errors import BookingConflict, BusinessRuleViolation, CustomerNotFound, NotFound
from app.repositories import customer_repository as customers
from app.repositories import maintenance_repository as maintenance
from app.repositories import payment_repository as payments
from app.repositories import rental_repository as rentals
from app.repositories import vehicle_repository as vehicles
from app.schemas.entities import RentalCreate, ReturnRequest
from app.services import availability_service, billing_service

EXCLUSION_VIOLATION = "23P01"


def to_out(r: dict) -> dict:
    t = today()
    paid = float(r.get("amount_paid") or 0)
    return {**r,
            "amount_paid": round(paid, 2),
            "balance_due": billing_service.balance_due(r, paid) if r["status"] != "cancelled" else 0.0,
            "is_overdue": r["status"] == "ongoing" and r["return_date"] < t}


def list_rentals(status: str | None = None, customer_id: int | None = None,
                 vehicle_id: int | None = None, limit: int = 500) -> list[dict]:
    with read_only() as conn:
        return [to_out(r) for r in rentals.list_rentals(conn, status=status, customer_id=customer_id,
                                                        vehicle_id=vehicle_id, limit=limit)]


def get_rental(rental_id: int) -> dict:
    with read_only() as conn:
        r = rentals.get(conn, rental_id)
    if r is None:
        raise NotFound(f"Rental #{rental_id} not found")
    return to_out(r)


def quote(vehicle_id: int, rental_date: date, return_date: date) -> dict:
    with read_only() as conn:
        v = vehicles.get(conn, vehicle_id)
        if v is None:
            raise NotFound(f"Vehicle #{vehicle_id} not found")
        found = availability_service.conflicts(conn, vehicle_id, rental_date, return_date)
    return {**billing_service.quote(v["rental_rate"], rental_date, return_date),
            "available": not found, "conflicts": found}


MAX_OPEN_RESERVATIONS = 3          # per customer in the self-service portal


def create_booking(data: RentalCreate, *, self_service: bool = False) -> dict:
    """self_service=True (customer portal): always "reserved" until staff hand over the keys."""
    t = today()
    if data.rental_date < t:
        raise BusinessRuleViolation("Rental date cannot be in the past")
    with transaction() as conn:
        if customers.get(conn, data.customer_id) is None:
            raise CustomerNotFound(f"Customer #{data.customer_id} not found")
        if self_service:
            customers.lock(conn, data.customer_id)          # serialises this customer's own requests
            if rentals.count_reserved(conn, data.customer_id) >= MAX_OPEN_RESERVATIONS:
                raise BusinessRuleViolation(
                    f"You already have {MAX_OPEN_RESERVATIONS} upcoming bookings; cancel one or contact the rental desk")
        # 1. Lock the vehicle row: a second booking for the same car waits here until we commit.
        vehicle = vehicles.get(conn, data.vehicle_id, for_update=True)
        if vehicle is None:
            raise NotFound(f"Vehicle #{data.vehicle_id} not found")
        # 2. Check real overlaps (bookings + maintenance), not the stored status.
        found = availability_service.conflicts(conn, data.vehicle_id, data.rental_date, data.return_date)
        if found:
            raise BookingConflict("Vehicle already booked for these dates", {"conflicts": _jsonable(found)})
        # 3. Price it.
        calc = billing_service.quote(vehicle["rental_rate"], data.rental_date, data.return_date)
        status = "ongoing" if data.rental_date <= t and not self_service else "reserved"
        # 4. Insert. The exclusion constraint is the last line of defence.
        try:
            rental_id = rentals.insert(conn, customer_id=data.customer_id, vehicle_id=data.vehicle_id,
                                       rental_date=data.rental_date, return_date=data.return_date,
                                       total_amount=calc["total_amount"], status=status)
        except IntegrityError as e:
            if getattr(e.orig, "sqlstate", None) == EXCLUSION_VIOLATION:
                raise BookingConflict("Vehicle already booked for these dates") from None
            raise
        if status == "ongoing":
            availability_service.recompute_status(conn, data.vehicle_id)
        rental = rentals.get(conn, rental_id)
    return {"rental": to_out(rental), "calculation": calc}  # type: ignore[arg-type]


def start_rental(rental_id: int) -> dict:
    """Pickup: a reservation becomes an ongoing rental."""
    t = today()
    with transaction() as conn:
        r = _locked(conn, rental_id)
        if r["status"] != "reserved":
            raise BusinessRuleViolation(f"Only reserved rentals can be picked up (this one is {r['status']})")
        if r["rental_date"] > t:
            raise BusinessRuleViolation(f"Pickup opens on {r['rental_date'].isoformat()}")
        if maintenance.overlapping(conn, r["vehicle_id"], t, t, t):
            raise BusinessRuleViolation("Vehicle is under maintenance today")
        rentals.set_status(conn, rental_id, "ongoing")
        availability_service.recompute_status(conn, r["vehicle_id"])
        return to_out(rentals.get(conn, rental_id))  # type: ignore[arg-type]


def return_vehicle(rental_id: int, req: ReturnRequest) -> dict:
    t = today()
    actual = req.actual_return_date or t
    with transaction() as conn:
        r = _locked(conn, rental_id)
        if r["status"] != "ongoing":
            raise BusinessRuleViolation(f"Only ongoing rentals can be returned (this one is {r['status']})")
        if actual < r["rental_date"]:
            raise BusinessRuleViolation("Return date cannot be before the rental start date")
        if actual > t:
            raise BusinessRuleViolation("Return date cannot be in the future")
        days_late, fee = billing_service.late_fee(billing_service.booked_daily_rate(r), r["return_date"], actual)
        rentals.complete(conn, rental_id, actual_return_date=actual, late_fee=fee,
                         damage_reported=req.damage_reported, damage_notes=req.damage_notes)
        damage_id = None
        if req.damage_reported:
            m = maintenance.create(conn, {
                "vehicle_id": r["vehicle_id"], "service_date": t, "status": "scheduled", "issue_type": "damage",
                "cost": 0, "description": f"Damage inspection after rental #{rental_id}: "
                                         f"{(req.damage_notes or 'reported at return').strip()}"})
            damage_id = m["maintenance_id"]
        status = availability_service.recompute_status(conn, r["vehicle_id"])
        rental = to_out(rentals.get(conn, rental_id))  # type: ignore[arg-type]
    return {"rental": rental, "days_late": days_late, "late_fee": fee, "vehicle_status": status,
            "damage_maintenance_id": damage_id}


def cancel(rental_id: int) -> dict:
    with transaction() as conn:
        r = _locked(conn, rental_id)
        if r["status"] != "reserved":
            raise BusinessRuleViolation(
                "Only reserved (not yet picked up) rentals can be cancelled; ongoing rentals must be returned")
        rentals.set_status(conn, rental_id, "cancelled")
        refunded = payments.refund_all(conn, rental_id)
        availability_service.recompute_status(conn, r["vehicle_id"])
        out = to_out(rentals.get(conn, rental_id))  # type: ignore[arg-type]
    return {"rental": out, "payments_refunded": refunded}


def customer_history(customer_id: int) -> list[dict]:
    with read_only() as conn:
        if customers.get(conn, customer_id) is None:
            raise CustomerNotFound(f"Customer #{customer_id} not found")
        return [to_out(r) for r in rentals.list_rentals(conn, customer_id=customer_id)]


def _locked(conn: Connection, rental_id: int) -> dict:
    r = rentals.lock(conn, rental_id)
    if r is None:
        raise NotFound(f"Rental #{rental_id} not found")
    return r


def _jsonable(items: list[dict]) -> list[dict]:
    return [{k: (v.isoformat() if isinstance(v, date) else v) for k, v in i.items()} for i in items]
