from datetime import date
from ..repositories import vehicle_repository as vrepo
from ..repositories.base import one


def rental_days(rental_date: date, return_date: date) -> int:
    """Billable days: calendar days between dates, minimum one."""
    return max((return_date - rental_date).days, 1)


def conflict_reason(c, vehicle_id: int, d_from: date, d_to: date, skip_rental: int | None = None) -> str | None:
    r = one(c, """SELECT rental_date, return_date, status FROM rentals WHERE vehicle_id=:v AND status IN ('reserved','ongoing')
                  AND rental_date <= :t AND return_date >= :f AND (CAST(:s AS int) IS NULL OR rental_id <> CAST(:s AS int))
                  ORDER BY rental_date LIMIT 1""", v=vehicle_id, f=d_from, t=d_to, s=skip_rental)
    if r:
        return f"Vehicle already booked from {r['rental_date']} to {r['return_date']}"
    m = one(c, """SELECT service_date, status, description FROM maintenance WHERE vehicle_id=:v AND status IN ('scheduled','in_progress')
                  AND (service_date BETWEEN :f AND :t OR (status='in_progress' AND :f <= CURRENT_DATE)) LIMIT 1""",
            v=vehicle_id, f=d_from, t=d_to)
    if m:
        return f"Vehicle is under maintenance ({m['description']}, {m['service_date']})"
    if not vrepo.is_free(c, vehicle_id, d_from, d_to, skip_rental):
        return "Vehicle is not available for these dates"
    return None


def check_availability(c, vehicle_id: int, d_from: date, d_to: date) -> dict:
    reason = conflict_reason(c, vehicle_id, d_from, d_to)
    return {"vehicle_id": vehicle_id, "date_from": d_from, "date_to": d_to,
            "available": reason is None, "reason": reason}


def available_vehicles(c, d_from: date, d_to: date, **filters):
    return vrepo.list_vehicles(c, d_from=d_from, d_to=d_to, **filters)
