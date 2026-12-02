from sqlalchemy.engine import Connection

from app.repositories._base import fetch_one


def get_by_email(conn: Connection, email: str) -> dict | None:
    return fetch_one(conn, "SELECT * FROM admins WHERE lower(email) = lower(:e)", {"e": email})


def upsert(conn: Connection, email: str, password_hash: str) -> int:
    row = fetch_one(conn, """
        INSERT INTO admins (email, password_hash) VALUES (lower(:e), :h)
        ON CONFLICT (email) DO UPDATE SET password_hash = EXCLUDED.password_hash
        RETURNING admin_id
    """, {"e": email, "h": password_hash})
    return int(row["admin_id"])  # type: ignore[index]
