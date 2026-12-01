from .base import rows, one, execute

SELECT = """SELECT m.*, v.model AS vehicle_model, v.plate_number FROM maintenance m JOIN vehicles v ON v.vehicle_id=m.vehicle_id"""


def list_records(c, vehicle_id=None, status=None):
    where, p = ["1=1"], {}
    if vehicle_id: where.append("m.vehicle_id=:v"); p["v"] = vehicle_id
    if status: where.append("m.status=:s"); p["s"] = status
    return rows(c, f"{SELECT} WHERE {' AND '.join(where)} ORDER BY m.service_date DESC, m.maintenance_id DESC", **p)


def get(c, mid: int):
    return one(c, f"{SELECT} WHERE m.maintenance_id=:i", i=mid)


def insert(c, d: dict):
    return one(c, """INSERT INTO maintenance(vehicle_id,service_date,description,cost,status,issue_type)
        VALUES(:vehicle_id,:service_date,:description,:cost,:status,:issue_type) RETURNING maintenance_id""", **d)


def update(c, mid: int, d: dict):
    if d:
        sets = ", ".join(f"{k}=:{k}" for k in d)
        execute(c, f"UPDATE maintenance SET {sets} WHERE maintenance_id=:_id", _id=mid, **d)


def delete(c, mid: int):
    return execute(c, "DELETE FROM maintenance WHERE maintenance_id=:i", i=mid)
