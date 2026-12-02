from datetime import date

from sqlalchemy.engine import Connection

from app.repositories._base import build_update, fetch_all, fetch_one, scalar

COLUMNS = (
    "plate_number", "model", "brand", "type", "rental_rate", "transmission",
    "seating_capacity", "fuel_type", "last_service_date", "next_service_due",
)

# A vehicle is free for [start, end] when no active rental and no open maintenance overlaps it.
# Overdue ongoing rentals are treated as still occupying the car up to today.
_FREE_CLAUSE = """
NOT EXISTS (
    SELECT 1 FROM rentals r
    WHERE r.vehicle_id = v.vehicle_id
      AND r.status IN ('reserved','ongoing')
      AND r.rental_date <= :end
      AND (CASE WHEN r.status = 'ongoing' THEN GREATEST(r.return_date, :today) ELSE r.return_date END) >= :start
)
AND NOT EXISTS (
    SELECT 1 FROM maintenance m
    WHERE m.vehicle_id = v.vehicle_id
      AND m.status IN ('scheduled','in_progress')
      AND m.service_date <= :end
      AND (CASE WHEN m.status = 'in_progress'
                THEN GREATEST(COALESCE(m.completion_date, m.service_date), :today)
                ELSE COALESCE(m.completion_date, m.service_date) END) >= :start
)
"""


def list_vehicles(conn: Connection, *, type: str | None = None, status: str | None = None,
                  q: str | None = None) -> list[dict]:
    sql = """
        SELECT v.*, (SELECT COUNT(*) FROM rentals r WHERE r.vehicle_id = v.vehicle_id
                     AND r.status <> 'cancelled') AS total_rentals
        FROM vehicles v WHERE 1=1
    """
    params: dict = {}
    if type:
        sql += " AND v.type = :type"
        params["type"] = type
    if status:
        sql += " AND v.availability_status = :status"
        params["status"] = status
    if q:
        sql += " AND (v.model ILIKE :q OR v.brand ILIKE :q OR v.plate_number ILIKE :q)"
        params["q"] = f"%{q}%"
    return fetch_all(conn, sql + " ORDER BY v.vehicle_id", params)


def search_free(conn: Connection, *, start: date, end: date, today: date, type: str | None = None,
                types: list[str] | None = None, max_rate: float | None = None,
                min_rate: float | None = None, min_seats: int | None = None,
                transmission: str | None = None, fuel_type: str | None = None,
                brand: str | None = None, limit: int = 100) -> list[dict]:
    """Vehicles with NO overlapping booking or maintenance in [start, end], plus optional filters."""
    sql = f"""
        SELECT v.*, (SELECT COUNT(*) FROM rentals r2 WHERE r2.vehicle_id = v.vehicle_id
                     AND r2.status <> 'cancelled') AS total_rentals
        FROM vehicles v
        WHERE {_FREE_CLAUSE}
    """
    params: dict = {"start": start, "end": end, "today": today, "limit": limit}
    if type:
        sql += " AND v.type = :type"
        params["type"] = type
    if types:
        sql += " AND v.type = ANY(:types)"
        params["types"] = list(types)
    if max_rate is not None:
        sql += " AND v.rental_rate <= :max_rate"
        params["max_rate"] = max_rate
    if min_rate is not None:
        sql += " AND v.rental_rate >= :min_rate"
        params["min_rate"] = min_rate
    if min_seats is not None:
        sql += " AND v.seating_capacity >= :min_seats"
        params["min_seats"] = min_seats
    if transmission:
        sql += " AND v.transmission = :transmission"
        params["transmission"] = transmission
    if fuel_type:
        sql += " AND v.fuel_type = :fuel_type"
        params["fuel_type"] = fuel_type
    if brand:
        sql += " AND v.brand ILIKE :brand"
        params["brand"] = f"%{brand}%"
    sql += " ORDER BY v.rental_rate, v.vehicle_id LIMIT :limit"
    return fetch_all(conn, sql, params)


def get(conn: Connection, vehicle_id: int, *, for_update: bool = False) -> dict | None:
    sql = "SELECT * FROM vehicles WHERE vehicle_id = :id"
    if for_update:
        sql += " FOR UPDATE"          # serialises concurrent bookings of the same vehicle
    return fetch_one(conn, sql, {"id": vehicle_id})


def create(conn: Connection, data: dict) -> dict:
    cols = [c for c in COLUMNS if c in data]
    sql = f"INSERT INTO vehicles ({', '.join(cols)}) VALUES ({', '.join(':' + c for c in cols)}) RETURNING *"
    return fetch_one(conn, sql, {c: data[c] for c in cols})  # type: ignore[return-value]


def update(conn: Connection, vehicle_id: int, data: dict) -> dict | None:
    sql, params = build_update("vehicles", "vehicle_id", vehicle_id, data, COLUMNS)
    return fetch_one(conn, sql, params)


def set_status(conn: Connection, vehicle_id: int, status: str) -> None:
    fetch_one(conn, "UPDATE vehicles SET availability_status = :s WHERE vehicle_id = :id RETURNING vehicle_id",
              {"s": status, "id": vehicle_id})


def set_rate(conn: Connection, vehicle_id: int, rate: float) -> dict | None:
    return fetch_one(conn, "UPDATE vehicles SET rental_rate = :r WHERE vehicle_id = :id RETURNING *",
                     {"r": rate, "id": vehicle_id})


def set_service_dates(conn: Connection, vehicle_id: int, last: date, next_due: date) -> None:
    fetch_one(conn, """UPDATE vehicles SET last_service_date = GREATEST(COALESCE(last_service_date, :last), :last),
                       next_service_due = :next WHERE vehicle_id = :id RETURNING vehicle_id""",
              {"last": last, "next": next_due, "id": vehicle_id})


def delete(conn: Connection, vehicle_id: int) -> bool:
    return fetch_one(conn, "DELETE FROM vehicles WHERE vehicle_id = :id RETURNING vehicle_id",
                     {"id": vehicle_id}) is not None


def count_rentals(conn: Connection, vehicle_id: int) -> int:
    return int(scalar(conn, "SELECT COUNT(*) FROM rentals WHERE vehicle_id = :id", {"id": vehicle_id}) or 0)


def all_ids(conn: Connection) -> list[int]:
    return [r["vehicle_id"] for r in fetch_all(conn, "SELECT vehicle_id FROM vehicles ORDER BY vehicle_id")]
