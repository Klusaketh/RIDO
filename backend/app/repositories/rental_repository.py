from datetime import date

from sqlalchemy.engine import Connection

from app.repositories._base import fetch_all, fetch_one

_SELECT = """
    SELECT r.*,
           c.name  AS customer_name,
           v.model AS vehicle_model, v.brand AS vehicle_brand, v.plate_number, v.type AS vehicle_type,
           v.rental_rate AS daily_rate,
           COALESCE((SELECT SUM(p.amount) FROM payments p
                     WHERE p.rental_id = r.rental_id AND p.payment_status = 'paid'), 0) AS amount_paid
    FROM rentals r
    JOIN customers c ON c.customer_id = r.customer_id
    JOIN vehicles  v ON v.vehicle_id  = r.vehicle_id
"""


def list_rentals(conn: Connection, *, status: str | None = None, customer_id: int | None = None,
                 vehicle_id: int | None = None, limit: int = 500, newest: bool = False) -> list[dict]:
    sql = _SELECT + " WHERE 1=1"
    params: dict = {"limit": limit}
    if status:
        sql += " AND r.status = :status"
        params["status"] = status
    if customer_id:
        sql += " AND r.customer_id = :cid"
        params["cid"] = customer_id
    if vehicle_id:
        sql += " AND r.vehicle_id = :vid"
        params["vid"] = vehicle_id
    if newest:                        # most recently booked first, for the dashboard
        sql += " AND r.created_at <= now() ORDER BY r.created_at DESC, r.rental_id DESC LIMIT :limit"
    else:
        sql += " ORDER BY r.rental_date DESC, r.rental_id DESC LIMIT :limit"
    return fetch_all(conn, sql, params)


def get(conn: Connection, rental_id: int) -> dict | None:
    return fetch_one(conn, _SELECT + " WHERE r.rental_id = :id", {"id": rental_id})


def lock(conn: Connection, rental_id: int) -> dict | None:
    return fetch_one(conn, "SELECT * FROM rentals WHERE rental_id = :id FOR UPDATE", {"id": rental_id})


def overlapping(conn: Connection, vehicle_id: int, start: date, end: date, today: date,
                exclude_rental_id: int | None = None) -> list[dict]:
    return fetch_all(conn, """
        SELECT rental_id, rental_date, return_date, status FROM rentals r
        WHERE r.vehicle_id = :vid
          AND r.status IN ('reserved','ongoing')
          AND r.rental_date <= :end
          AND (CASE WHEN r.status = 'ongoing' THEN GREATEST(r.return_date, :today) ELSE r.return_date END) >= :start
          AND (CAST(:exclude AS INTEGER) IS NULL OR r.rental_id <> :exclude)
        ORDER BY r.rental_date
    """, {"vid": vehicle_id, "start": start, "end": end, "today": today, "exclude": exclude_rental_id})


def has_ongoing(conn: Connection, vehicle_id: int) -> bool:
    return fetch_one(conn, "SELECT 1 AS x FROM rentals WHERE vehicle_id = :v AND status = 'ongoing' LIMIT 1",
                     {"v": vehicle_id}) is not None


def has_active(conn: Connection, *, vehicle_id: int | None = None, customer_id: int | None = None) -> bool:
    if vehicle_id is not None:
        return fetch_one(conn, """SELECT 1 AS x FROM rentals WHERE vehicle_id = :v
                                  AND status IN ('reserved','ongoing') LIMIT 1""", {"v": vehicle_id}) is not None
    return fetch_one(conn, """SELECT 1 AS x FROM rentals WHERE customer_id = :c
                              AND status IN ('reserved','ongoing') LIMIT 1""", {"c": customer_id}) is not None


def count_reserved(conn: Connection, customer_id: int) -> int:
    row = fetch_one(conn, "SELECT COUNT(*) AS n FROM rentals WHERE customer_id = :c AND status = 'reserved'",
                    {"c": customer_id})
    return int(row["n"])  # type: ignore[index]


def insert(conn: Connection, *, customer_id: int, vehicle_id: int, rental_date: date, return_date: date,
           total_amount: float, status: str) -> int:
    row = fetch_one(conn, """
        INSERT INTO rentals (customer_id, vehicle_id, rental_date, return_date, total_amount, status)
        VALUES (:c, :v, :s, :e, :t, :st) RETURNING rental_id
    """, {"c": customer_id, "v": vehicle_id, "s": rental_date, "e": return_date, "t": total_amount, "st": status})
    return int(row["rental_id"])  # type: ignore[index]


def set_status(conn: Connection, rental_id: int, status: str) -> None:
    fetch_one(conn, "UPDATE rentals SET status = :s WHERE rental_id = :id RETURNING rental_id",
              {"s": status, "id": rental_id})


def complete(conn: Connection, rental_id: int, *, actual_return_date: date, late_fee: float,
             damage_reported: bool, damage_notes: str | None) -> None:
    fetch_one(conn, """
        UPDATE rentals SET status = 'completed', actual_return_date = :a, late_fee = :f,
               damage_reported = :d, damage_notes = :n
        WHERE rental_id = :id RETURNING rental_id
    """, {"a": actual_return_date, "f": late_fee, "d": damage_reported, "n": damage_notes, "id": rental_id})
