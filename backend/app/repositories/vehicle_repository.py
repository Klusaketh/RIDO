from .base import rows, one, execute

# Status derived from real bookings/maintenance, never trusted from the stored column alone.
STATUS_EXPR = """CASE
  WHEN EXISTS (SELECT 1 FROM maintenance m WHERE m.vehicle_id=v.vehicle_id AND m.status='in_progress') THEN 'Under Maintenance'
  WHEN EXISTS (SELECT 1 FROM rentals r WHERE r.vehicle_id=v.vehicle_id AND r.status='ongoing') THEN 'Rented'
  ELSE 'Available' END"""

# True when vehicle v has NO conflicting rental or maintenance in [:d_from, :d_to] (inclusive).
FREE_EXPR = """
  NOT EXISTS (SELECT 1 FROM rentals r WHERE r.vehicle_id=v.vehicle_id AND r.status IN ('reserved','ongoing')
              AND r.rental_date <= :d_to AND r.return_date >= :d_from {skip_rental})
  AND NOT EXISTS (SELECT 1 FROM rentals r WHERE r.vehicle_id=v.vehicle_id AND r.status='ongoing'
              AND r.return_date < CURRENT_DATE AND :d_from <= CURRENT_DATE {skip_rental})
  AND NOT EXISTS (SELECT 1 FROM maintenance m WHERE m.vehicle_id=v.vehicle_id AND m.status IN ('scheduled','in_progress')
              AND (m.service_date BETWEEN :d_from AND :d_to OR (m.status='in_progress' AND :d_from <= CURRENT_DATE)))
"""


def free_expr(skip_rental: bool = False) -> str:
    return FREE_EXPR.format(skip_rental="AND r.rental_id <> :skip_rental" if skip_rental else "")


def list_vehicles(c, *, q=None, type=None, transmission=None, fuel_type=None, status=None,
                  min_seats=None, max_price=None, min_price=None, d_from=None, d_to=None):
    where, p = ["1=1"], {}
    if q:
        where.append("(v.model ILIKE :q OR v.brand ILIKE :q OR v.plate_number ILIKE :q)"); p["q"] = f"%{q}%"
    if type: where.append("v.type=:type"); p["type"] = type
    if transmission: where.append("v.transmission=:tr"); p["tr"] = transmission
    if fuel_type: where.append("v.fuel_type ILIKE :fuel"); p["fuel"] = fuel_type
    if min_seats: where.append("v.seating_capacity >= :ms"); p["ms"] = min_seats
    if max_price: where.append("v.rental_rate <= :mp"); p["mp"] = max_price
    if min_price: where.append("v.rental_rate >= :mnp"); p["mnp"] = min_price
    if d_from and d_to:
        where.append(free_expr()); p.update(d_from=d_from, d_to=d_to)
    sql = f"""SELECT v.*, ({STATUS_EXPR}) AS current_status FROM vehicles v
              WHERE {' AND '.join(where)} ORDER BY v.vehicle_id"""
    out = rows(c, sql, **p)
    if status:
        out = [v for v in out if v["current_status"] == status]
    return out


def get(c, vehicle_id: int):
    return one(c, f"SELECT v.*, ({STATUS_EXPR}) AS current_status FROM vehicles v WHERE vehicle_id=:i", i=vehicle_id)


def lock(c, vehicle_id: int):
    return one(c, "SELECT * FROM vehicles WHERE vehicle_id=:i FOR UPDATE", i=vehicle_id)


def is_free(c, vehicle_id: int, d_from, d_to, skip_rental: int | None = None) -> bool:
    p = dict(i=vehicle_id, d_from=d_from, d_to=d_to)
    if skip_rental: p["skip_rental"] = skip_rental
    r = one(c, f"SELECT ({free_expr(bool(skip_rental))}) AS free FROM vehicles v WHERE v.vehicle_id=:i", **p)
    return bool(r and r["free"])


def insert(c, d: dict):
    return one(c, """INSERT INTO vehicles(plate_number,model,brand,type,rental_rate,transmission,seating_capacity,fuel_type,last_service_date,next_service_due)
        VALUES(:plate_number,:model,:brand,:type,:rental_rate,:transmission,:seating_capacity,:fuel_type,:last_service_date,:next_service_due)
        RETURNING vehicle_id""", **d)


def update(c, vehicle_id: int, d: dict):
    if not d:
        return
    sets = ", ".join(f"{k}=:{k}" for k in d)
    execute(c, f"UPDATE vehicles SET {sets} WHERE vehicle_id=:_id", _id=vehicle_id, **d)


def delete(c, vehicle_id: int):
    return execute(c, "DELETE FROM vehicles WHERE vehicle_id=:i", i=vehicle_id)


def sync_status(c, vehicle_id: int | None = None):
    """Keep the stored availability_status column in step with the derived status."""
    execute(c, f"""UPDATE vehicles v SET availability_status = ({STATUS_EXPR})
                   WHERE (CAST(:i AS int) IS NULL OR v.vehicle_id=CAST(:i AS int))""", i=vehicle_id)


def refresh_service_dates(c, vehicle_id: int):
    execute(c, """UPDATE vehicles v SET
        last_service_date = (SELECT max(service_date) FROM maintenance m WHERE m.vehicle_id=v.vehicle_id AND m.status='completed' AND m.issue_type IN ('service','repair')),
        next_service_due = COALESCE((SELECT max(service_date) FROM maintenance m WHERE m.vehicle_id=v.vehicle_id AND m.status='completed' AND m.issue_type IN ('service','repair')) + 90, next_service_due)
        WHERE v.vehicle_id=:i""", i=vehicle_id)
