from datetime import date

from sqlalchemy.engine import Connection

from app.repositories._base import build_update, fetch_all, fetch_one

COLUMNS = ("vehicle_id", "service_date", "completion_date", "description", "cost", "status", "issue_type")

_SELECT = """
    SELECT m.*, v.model AS vehicle_model, v.plate_number
    FROM maintenance m JOIN vehicles v ON v.vehicle_id = m.vehicle_id
"""


def list_maintenance(conn: Connection, *, vehicle_id: int | None = None, status: str | None = None) -> list[dict]:
    sql = _SELECT + " WHERE 1=1"
    params: dict = {}
    if vehicle_id:
        sql += " AND m.vehicle_id = :v"
        params["v"] = vehicle_id
    if status:
        sql += " AND m.status = :s"
        params["s"] = status
    return fetch_all(conn, sql + " ORDER BY m.service_date DESC, m.maintenance_id DESC", params)


def get(conn: Connection, maintenance_id: int) -> dict | None:
    return fetch_one(conn, _SELECT + " WHERE m.maintenance_id = :id", {"id": maintenance_id})


def create(conn: Connection, data: dict) -> dict:
    cols = [c for c in COLUMNS if c in data]
    sql = f"INSERT INTO maintenance ({', '.join(cols)}) VALUES ({', '.join(':' + c for c in cols)}) RETURNING maintenance_id"
    new_id = fetch_one(conn, sql, {c: data[c] for c in cols})["maintenance_id"]  # type: ignore[index]
    return get(conn, new_id)  # type: ignore[return-value]


def update(conn: Connection, maintenance_id: int, data: dict) -> dict | None:
    sql, params = build_update("maintenance", "maintenance_id", maintenance_id, data, COLUMNS)
    if fetch_one(conn, sql, params) is None:
        return None
    return get(conn, maintenance_id)


def delete(conn: Connection, maintenance_id: int) -> dict | None:
    return fetch_one(conn, "DELETE FROM maintenance WHERE maintenance_id = :id RETURNING vehicle_id",
                     {"id": maintenance_id})


def overlapping(conn: Connection, vehicle_id: int, start: date, end: date, today: date) -> list[dict]:
    return fetch_all(conn, """
        SELECT maintenance_id, service_date, completion_date, status, description FROM maintenance m
        WHERE m.vehicle_id = :v AND m.status IN ('scheduled','in_progress')
          AND m.service_date <= :end
          AND (CASE WHEN m.status = 'in_progress'
                    THEN GREATEST(COALESCE(m.completion_date, m.service_date), :today)
                    ELSE COALESCE(m.completion_date, m.service_date) END) >= :start
    """, {"v": vehicle_id, "start": start, "end": end, "today": today})


def last_completed_service(conn: Connection, vehicle_id: int) -> date | None:
    row = fetch_one(conn, """SELECT MAX(COALESCE(completion_date, service_date)) AS d FROM maintenance
                             WHERE vehicle_id = :v AND status = 'completed'""", {"v": vehicle_id})
    return row["d"] if row else None
