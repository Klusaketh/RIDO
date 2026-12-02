from sqlalchemy.engine import Connection

from app.repositories._base import build_update, fetch_all, fetch_one, scalar

COLUMNS = ("name", "email", "phone", "driver_license", "address")

_SELECT = """
    SELECT c.*,
           (SELECT COUNT(*) FROM rentals r WHERE r.customer_id = c.customer_id AND r.status <> 'cancelled') AS total_rentals,
           (SELECT COALESCE(SUM(p.amount),0) FROM payments p JOIN rentals r ON r.rental_id = p.rental_id
             WHERE r.customer_id = c.customer_id AND p.payment_status = 'paid') AS total_spent
    FROM customers c
"""


def list_customers(conn: Connection, q: str | None = None) -> list[dict]:
    if q:
        return fetch_all(conn, _SELECT + """ WHERE c.name ILIKE :q OR c.email ILIKE :q OR c.phone ILIKE :q
                                              ORDER BY c.name""", {"q": f"%{q}%"})
    return fetch_all(conn, _SELECT + " ORDER BY c.name")


def get(conn: Connection, customer_id: int) -> dict | None:
    return fetch_one(conn, _SELECT + " WHERE c.customer_id = :id", {"id": customer_id})


def create(conn: Connection, data: dict) -> dict:
    cols = [c for c in COLUMNS if c in data]
    sql = f"INSERT INTO customers ({', '.join(cols)}) VALUES ({', '.join(':' + c for c in cols)}) RETURNING customer_id"
    new_id = fetch_one(conn, sql, {c: data[c] for c in cols})["customer_id"]  # type: ignore[index]
    return get(conn, new_id)  # type: ignore[return-value]


def update(conn: Connection, customer_id: int, data: dict) -> dict | None:
    sql, params = build_update("customers", "customer_id", customer_id, data, COLUMNS)
    if fetch_one(conn, sql, params) is None:
        return None
    return get(conn, customer_id)


def delete(conn: Connection, customer_id: int) -> bool:
    return fetch_one(conn, "DELETE FROM customers WHERE customer_id = :id RETURNING customer_id",
                     {"id": customer_id}) is not None


def count_rentals(conn: Connection, customer_id: int) -> int:
    return int(scalar(conn, "SELECT COUNT(*) FROM rentals WHERE customer_id = :id", {"id": customer_id}) or 0)


def history_stats(conn: Connection, customer_id: int, today) -> dict:
    """Behavioural counters used by recommendation (type preference) and rental-risk views."""
    return fetch_one(conn, """
        SELECT
          COUNT(*) FILTER (WHERE r.status = 'completed')                                         AS completed,
          COUNT(*) FILTER (WHERE r.status = 'cancelled')                                         AS cancelled,
          COUNT(*) FILTER (WHERE r.actual_return_date > r.return_date)                           AS late_returns,
          COUNT(*) FILTER (WHERE r.damage_reported)                                              AS damage_reports,
          COUNT(*) FILTER (WHERE r.status = 'ongoing' AND r.return_date < :today)                AS overdue_now
        FROM rentals r WHERE r.customer_id = :id
    """, {"id": customer_id, "today": today}) or {}


def rental_profile(conn: Connection, customer_id: int) -> tuple[dict[str, int], dict[int, int]] | None:
    """(rentals per type, trouble-free completed rentals per vehicle), or None when there is no such customer."""
    rows = fetch_all(conn, """
        SELECT v.type, r.vehicle_id,
               COUNT(r.rental_id) FILTER (WHERE r.status <> 'cancelled')                          AS n,
               COUNT(r.rental_id) FILTER (WHERE r.status = 'completed' AND NOT r.damage_reported) AS ok
        FROM customers c LEFT JOIN rentals r USING (customer_id) LEFT JOIN vehicles v USING (vehicle_id)
        WHERE c.customer_id = :id GROUP BY v.type, r.vehicle_id
    """, {"id": customer_id})
    if not rows:
        return None
    types: dict[str, int] = {}
    for r in rows:
        if r["n"]:
            types[r["type"]] = types.get(r["type"], 0) + int(r["n"])
    return types, {r["vehicle_id"]: int(r["ok"]) for r in rows if r["ok"]}


def lock(conn: Connection, customer_id: int) -> None:
    fetch_one(conn, "SELECT customer_id FROM customers WHERE customer_id = :id FOR UPDATE", {"id": customer_id})


# ------------------------------------------------------- portal logins
def email_taken(conn: Connection, email: str) -> bool:
    return bool(scalar(conn, """SELECT EXISTS (SELECT 1 FROM customers WHERE lower(email) = lower(:e))
                                    OR EXISTS (SELECT 1 FROM admins WHERE lower(email) = lower(:e))""", {"e": email}))


def get_account(conn: Connection, email: str) -> dict | None:
    return fetch_one(conn, """SELECT c.customer_id, c.name, c.email, a.password_hash
                              FROM customer_accounts a JOIN customers c USING (customer_id)
                              WHERE lower(c.email) = lower(:e)
                              ORDER BY c.customer_id LIMIT 1""", {"e": email})


def set_account(conn: Connection, customer_id: int, password_hash: str) -> None:
    fetch_one(conn, """INSERT INTO customer_accounts (customer_id, password_hash) VALUES (:id, :h)
                       ON CONFLICT (customer_id) DO UPDATE SET password_hash = EXCLUDED.password_hash
                       RETURNING customer_id""", {"id": customer_id, "h": password_hash})
