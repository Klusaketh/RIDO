"""Vehicles, customers and maintenance: CRUD plus their business rules."""
from datetime import date, timedelta

from app.core.config import today
from app.core.database import read_only, transaction
from app.core.errors import BusinessRuleViolation, Conflict, CustomerNotFound, NotFound
from app.repositories import customer_repository as customers
from app.repositories import maintenance_repository as maintenance
from app.repositories import rental_repository as rentals
from app.repositories import vehicle_repository as vehicles
from app.schemas.entities import (
    CustomerCreate, CustomerUpdate, MaintenanceCreate, MaintenanceUpdate, VehicleCreate, VehicleUpdate,
)
from app.services import availability_service, billing_service

TWO_WHEELERS = {"Bike", "Scooter"}


def service_interval_days(vehicle_type: str) -> int:
    return 60 if vehicle_type in TWO_WHEELERS else 90


# ---------------------------------------------------------------- vehicles
def list_vehicles(type: str | None = None, status: str | None = None, q: str | None = None,
                  start: date | None = None, end: date | None = None) -> list[dict]:
    if start or end:
        s = start or end or today()
        e = end or s
        if e < s:
            raise BusinessRuleViolation("'to' must be on or after 'from'")
        rows = availability_service.search(start=s, end=e, type=type)
        rows = [{**r, "estimate": billing_service.quote(r["rental_rate"], s, e)} for r in rows
                if not status or r["availability_status"] == status]
        return [r for r in rows if not q or q.lower() in f"{r['brand']} {r['model']} {r['plate_number']}".lower()]
    with read_only() as conn:
        return vehicles.list_vehicles(conn, type=type, status=status, q=q)


def get_vehicle(vehicle_id: int) -> dict:
    with read_only() as conn:
        v = vehicles.get(conn, vehicle_id)
    if v is None:
        raise NotFound(f"Vehicle #{vehicle_id} not found")
    return v


def create_vehicle(data: VehicleCreate) -> dict:
    payload = data.model_dump()
    if payload.get("last_service_date") and not payload.get("next_service_due"):
        payload["next_service_due"] = payload["last_service_date"] + timedelta(days=service_interval_days(data.type))
    with transaction() as conn:
        return vehicles.create(conn, payload)


def update_vehicle(vehicle_id: int, data: VehicleUpdate) -> dict:
    payload = data.model_dump(exclude_unset=True)
    if not payload:
        raise BusinessRuleViolation("Nothing to update")
    if "rental_rate" in payload:
        raise BusinessRuleViolation("Change prices with POST /api/vehicles/{id}/rate (requires confirmation)")
    with transaction() as conn:
        v = vehicles.update(conn, vehicle_id, payload)
        if v is None:
            raise NotFound(f"Vehicle #{vehicle_id} not found")
        return v


def apply_rate(vehicle_id: int, rate: float, confirm: bool) -> dict:
    if not confirm:
        raise BusinessRuleViolation("Price changes need explicit admin confirmation (confirm=true)")
    with transaction() as conn:
        before = vehicles.get(conn, vehicle_id, for_update=True)
        if before is None:
            raise NotFound(f"Vehicle #{vehicle_id} not found")
        after = vehicles.set_rate(conn, vehicle_id, round(rate, 2))
    return {"vehicle": after, "previous_rate": float(before["rental_rate"]),
            "note": "Applies to new bookings only; existing bookings keep their agreed price."}


def delete_vehicle(vehicle_id: int) -> None:
    with transaction() as conn:
        if vehicles.get(conn, vehicle_id, for_update=True) is None:
            raise NotFound(f"Vehicle #{vehicle_id} not found")
        if rentals.has_active(conn, vehicle_id=vehicle_id):
            raise Conflict("Vehicle has active or upcoming rentals; complete or cancel them first")
        if vehicles.count_rentals(conn, vehicle_id):
            raise Conflict("Vehicle has rental history and is kept for records/invoices; it cannot be deleted")
        vehicles.delete(conn, vehicle_id)


# --------------------------------------------------------------- customers
def list_customers(q: str | None = None) -> list[dict]:
    with read_only() as conn:
        return customers.list_customers(conn, q)


def get_customer(customer_id: int) -> dict:
    with read_only() as conn:
        c = customers.get(conn, customer_id)
    if c is None:
        raise CustomerNotFound(f"Customer #{customer_id} not found")
    return c


def create_customer(data: CustomerCreate) -> dict:
    with transaction() as conn:
        return customers.create(conn, data.model_dump())


def update_customer(customer_id: int, data: CustomerUpdate) -> dict:
    payload = data.model_dump(exclude_unset=True)
    if not payload:
        raise BusinessRuleViolation("Nothing to update")
    if "driver_license" in payload and payload["driver_license"]:
        payload["driver_license"] = payload["driver_license"].strip().upper()
    with transaction() as conn:
        c = customers.update(conn, customer_id, payload)
        if c is None:
            raise CustomerNotFound(f"Customer #{customer_id} not found")
        return c


def delete_customer(customer_id: int) -> None:
    with transaction() as conn:
        if customers.get(conn, customer_id) is None:
            raise CustomerNotFound(f"Customer #{customer_id} not found")
        if customers.count_rentals(conn, customer_id):
            raise Conflict("Customer has rental history (kept for invoices); it cannot be deleted")
        customers.delete(conn, customer_id)


# ------------------------------------------------------------- maintenance
def list_maintenance(vehicle_id: int | None = None, status: str | None = None) -> list[dict]:
    with read_only() as conn:
        return maintenance.list_maintenance(conn, vehicle_id=vehicle_id, status=status)


def create_maintenance(data: MaintenanceCreate) -> dict:
    payload = data.model_dump()
    with transaction() as conn:
        v = vehicles.get(conn, data.vehicle_id, for_update=True)
        if v is None:
            raise NotFound(f"Vehicle #{data.vehicle_id} not found")
        if data.status in ("scheduled", "in_progress"):
            end = data.completion_date or data.service_date
            clash = rentals.overlapping(conn, data.vehicle_id, data.service_date, end, today())
            if clash:
                ids = ", ".join(f"#{c['rental_id']}" for c in clash)
                raise Conflict(f"Vehicle is booked in that period (rental {ids}); reschedule the maintenance "
                               f"or cancel the booking first")
        if data.status == "completed" and not payload.get("completion_date"):
            payload["completion_date"] = data.service_date
        m = maintenance.create(conn, payload)
        _after_change(conn, v, m)
        return maintenance.get(conn, m["maintenance_id"])  # type: ignore[return-value]


def update_maintenance(maintenance_id: int, data: MaintenanceUpdate) -> dict:
    payload = data.model_dump(exclude_unset=True)
    if not payload:
        raise BusinessRuleViolation("Nothing to update")
    with transaction() as conn:
        current = maintenance.get(conn, maintenance_id)
        if current is None:
            raise NotFound(f"Maintenance #{maintenance_id} not found")
        if payload.get("status") == "completed" and not payload.get("completion_date") and not current["completion_date"]:
            payload["completion_date"] = max(today(), payload.get("service_date") or current["service_date"])
        m = maintenance.update(conn, maintenance_id, payload)
        v = vehicles.get(conn, m["vehicle_id"])  # type: ignore[index]
        _after_change(conn, v, m)  # type: ignore[arg-type]
        return maintenance.get(conn, maintenance_id)  # type: ignore[return-value]


def delete_maintenance(maintenance_id: int) -> None:
    with transaction() as conn:
        row = maintenance.delete(conn, maintenance_id)
        if row is None:
            raise NotFound(f"Maintenance #{maintenance_id} not found")
        availability_service.recompute_status(conn, row["vehicle_id"])


def _after_change(conn, vehicle: dict, m: dict) -> None:
    """A completed routine service moves the vehicle's service dates forward; status is re-derived."""
    if m["status"] == "completed" and m["issue_type"] == "service":
        done = m["completion_date"] or m["service_date"]
        vehicles.set_service_dates(conn, vehicle["vehicle_id"], done,
                                   done + timedelta(days=service_interval_days(vehicle["type"])))
    availability_service.recompute_status(conn, vehicle["vehicle_id"])
