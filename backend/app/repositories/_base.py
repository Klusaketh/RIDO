"""Small helpers shared by repositories. Repositories are the ONLY place SQL lives."""
from typing import Any, Iterable

from sqlalchemy import text
from sqlalchemy.engine import Connection


def fetch_all(conn: Connection, sql: str, params: dict | None = None) -> list[dict[str, Any]]:
    return [dict(r) for r in conn.execute(text(sql), params or {}).mappings().all()]


def fetch_one(conn: Connection, sql: str, params: dict | None = None) -> dict[str, Any] | None:
    row = conn.execute(text(sql), params or {}).mappings().first()
    return dict(row) if row else None


def scalar(conn: Connection, sql: str, params: dict | None = None) -> Any:
    return conn.execute(text(sql), params or {}).scalar()


def build_update(table: str, pk: str, pk_value: int, data: dict, allowed: Iterable[str]) -> tuple[str, dict]:
    """UPDATE with a whitelist of column names (never user-supplied identifiers)."""
    cols = [c for c in allowed if c in data]
    if not cols:
        raise ValueError("Nothing to update")
    sets = ", ".join(f"{c} = :{c}" for c in cols)
    params = {c: data[c] for c in cols}
    params["_pk"] = pk_value
    return f"UPDATE {table} SET {sets} WHERE {pk} = :_pk RETURNING *", params
