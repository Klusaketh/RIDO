from sqlalchemy.engine import Connection

from app.repositories._base import fetch_all, fetch_one, scalar

_SELECT = """
    SELECT p.*, c.name AS customer_name, v.model AS vehicle_model
    FROM payments p
    JOIN rentals r   ON r.rental_id = p.rental_id
    JOIN customers c ON c.customer_id = r.customer_id
    JOIN vehicles v  ON v.vehicle_id = r.vehicle_id
"""


def list_payments(conn: Connection, *, rental_id: int | None = None, method: str | None = None,
                  limit: int = 500) -> list[dict]:
    sql = _SELECT + " WHERE 1=1"
    params: dict = {"limit": limit}
    if rental_id:
        sql += " AND p.rental_id = :rid"
        params["rid"] = rental_id
    if method:
        sql += " AND p.payment_method = :m"
        params["m"] = method
    return fetch_all(conn, sql + " ORDER BY p.payment_date DESC, p.payment_id DESC LIMIT :limit", params)


def get(conn: Connection, payment_id: int) -> dict | None:
    return fetch_one(conn, _SELECT + " WHERE p.payment_id = :id", {"id": payment_id})


def insert(conn: Connection, *, rental_id: int, amount: float, method: str, status: str, ref: str) -> int:
    row = fetch_one(conn, """
        INSERT INTO payments (rental_id, amount, payment_method, payment_status, transaction_ref)
        VALUES (:r, :a, :m, :s, :ref) RETURNING payment_id
    """, {"r": rental_id, "a": amount, "m": method, "s": status, "ref": ref})
    return int(row["payment_id"])  # type: ignore[index]


def sum_paid(conn: Connection, rental_id: int) -> float:
    return float(scalar(conn, """SELECT COALESCE(SUM(amount),0) FROM payments
                                 WHERE rental_id = :r AND payment_status = 'paid'""", {"r": rental_id}) or 0)


def refund_all(conn: Connection, rental_id: int) -> int:
    rows = fetch_all(conn, """UPDATE payments SET payment_status = 'refunded'
                              WHERE rental_id = :r AND payment_status IN ('paid','pending') RETURNING payment_id""",
                     {"r": rental_id})
    return len(rows)
