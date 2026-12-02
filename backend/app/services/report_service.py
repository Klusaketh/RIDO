"""Reports, dashboard aggregates and CSV export."""
import csv
import io
from datetime import date

from app.core.config import today
from app.core.database import parallel, read_only
from app.core.errors import BusinessRuleViolation
from app.repositories import payment_repository as payments
from app.repositories import rental_repository as rentals
from app.repositories import report_repository as reports
from app.repositories import vehicle_repository as vehicles
from app.repositories import customer_repository as customers


def _num(d: dict) -> dict:
    """NUMERIC -> float so JSON consumers get numbers."""
    from decimal import Decimal
    return {k: (float(v) if isinstance(v, Decimal) else v) for k, v in d.items()}


def summary() -> dict:
    with read_only() as conn:
        return _num(reports.summary(conn, today()))


def revenue_trend(months: int = 12) -> list[dict]:
    with read_only() as conn:
        return [_num(r) for r in reports.revenue_trend(conn, today(), months)]


def most_rented(limit: int = 10) -> list[dict]:
    with read_only() as conn:
        return [_num(r) for r in reports.most_rented(conn, limit)]


def top_customers(limit: int = 10) -> list[dict]:
    with read_only() as conn:
        return [_num(r) for r in reports.top_customers(conn, limit)]


def maintenance_costs() -> dict:
    with read_only() as conn:
        data = reports.maintenance_costs(conn, today())
    return {k: [_num(r) for r in v] for k, v in data.items()}


def dashboard() -> dict:
    t = today()
    summary_, trend, by_type, methods, recent, most, activity, due = parallel(
        lambda c: reports.summary(c, t),
        lambda c: reports.revenue_trend(c, t, 12),
        lambda c: reports.rentals_by_type(c),
        lambda c: reports.payment_methods(c),
        lambda c: rentals.list_rentals(c, limit=7, newest=True),
        lambda c: reports.most_rented(c, 5),
        lambda c: reports.recent_activity(c, 10),
        lambda c: reports.service_due(c, t, 14),
    )
    nums = lambda rows: [_num(r) for r in rows]  # noqa: E731
    return {"summary": _num(summary_), "revenue_trend": nums(trend), "rentals_by_type": nums(by_type),
            "payment_methods": nums(methods), "recent_bookings": nums(recent), "most_rented": nums(most),
            "recent_activity": nums(activity), "service_due": due, "as_of": t.isoformat()}


EXPORTS = ("rentals", "payments", "vehicles", "customers", "most-rented", "top-customers", "revenue-trend")


def export_csv(kind: str) -> str:
    if kind not in EXPORTS:
        raise BusinessRuleViolation(f"Unknown export '{kind}'. Use one of: {', '.join(EXPORTS)}")
    t = today()
    with read_only() as conn:
        rows: list[dict] = {
            "rentals": lambda: rentals.list_rentals(conn, limit=100000),
            "payments": lambda: payments.list_payments(conn, limit=100000),
            "vehicles": lambda: vehicles.list_vehicles(conn),
            "customers": lambda: [{k: v for k, v in c.items() if k != "driver_license"}
                                  for c in customers.list_customers(conn)],
            "most-rented": lambda: reports.most_rented(conn, 100),
            "top-customers": lambda: reports.top_customers(conn, 100),
            "revenue-trend": lambda: reports.revenue_trend(conn, t, 12),
        }[kind]()
    buf = io.StringIO()
    if rows:
        w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (v.isoformat() if isinstance(v, date) else v) for k, v in r.items()})
    return buf.getvalue()
