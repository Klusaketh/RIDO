"""Availability is COMPUTED from bookings + maintenance, never trusted from the stored status alone."""
from datetime import date

from sqlalchemy.engine import Connection

from app.core.config import today
from app.core.database import read_only
from app.core.errors import NotFound
from app.repositories import maintenance_repository as maintenance
from app.repositories import rental_repository as rentals
from app.repositories import vehicle_repository as vehicles


def conflicts(conn: Connection, vehicle_id: int, start: date, end: date,
              exclude_rental_id: int | None = None) -> list[dict]:
    t = today()
    out = [{"kind": "rental", "id": r["rental_id"], "from": r["rental_date"], "to": r["return_date"],
            "status": r["status"]}
           for r in rentals.overlapping(conn, vehicle_id, start, end, t, exclude_rental_id)]
    out += [{"kind": "maintenance", "id": m["maintenance_id"], "from": m["service_date"],
             "to": m["completion_date"] or m["service_date"], "status": m["status"], "description": m["description"]}
            for m in maintenance.overlapping(conn, vehicle_id, start, end, t)]
    return out


def check(vehicle_id: int, start: date, end: date) -> dict:
    with read_only() as conn:
        if vehicles.get(conn, vehicle_id) is None:
            raise NotFound(f"Vehicle #{vehicle_id} not found")
        found = conflicts(conn, vehicle_id, start, end)
    return {"vehicle_id": vehicle_id, "start": start, "end": end, "available": not found, "conflicts": found}


def recompute_status(conn: Connection, vehicle_id: int) -> str:
    """Derive the display status for *today* and store it (the stored value is only a cache)."""
    t = today()
    if maintenance.overlapping(conn, vehicle_id, t, t, t):
        status = "Under Maintenance"
    elif rentals.has_ongoing(conn, vehicle_id):
        status = "Rented"
    else:
        status = "Available"
    vehicles.set_status(conn, vehicle_id, status)
    return status


def search(*, start: date, end: date, **filters) -> list[dict]:
    with read_only() as conn:
        return vehicles.search_free(conn, start=start, end=end, today=today(), **filters)
