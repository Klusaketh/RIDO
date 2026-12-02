"""Reports, dashboard aggregates and CSV export."""
import csv
import io
from datetime import date

from app.core.config import today
from app.core.database import read_only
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
    with read_only() as conn:
        return {
            "summary": _num(reports.summary(conn, t)),
            "revenue_trend": [_num(r) for r in reports.revenue_trend(conn, t, 12)],
            "rentals_by_type": [_num(r) for r in reports.rentals_by_type(conn)],
            "payment_methods": [_num(r) for r in reports.payment_methods(conn)],
            "recent_bookings": [_num(r) for r in rentals.list_rentals(conn, limit=7, newest=True)],
            "most_rented": [_num(r) for r in reports.most_rented(conn, 5)],
            "recent_activity": [_num(r) for r in reports.recent_activity(conn, 10)],
            "service_due": reports.service_due(conn, t, 14),
            "as_of": t.isoformat(),
        }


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
