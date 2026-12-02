"""Billing rules: rental duration, cost, late fees, payments (SIMULATED) and invoices."""
import math
import secrets
from datetime import date

from sqlalchemy.engine import Connection

from app.core.config import get_settings, today
from app.core.database import read_only, transaction
from app.core.errors import BusinessRuleViolation, NotFound
from app.repositories import customer_repository as customers
from app.repositories import payment_repository as payments
from app.repositories import rental_repository as rentals
from app.repositories import vehicle_repository as vehicles
from app.schemas.entities import PaymentCreate


def rental_days(rental_date: date, return_date: date) -> int:
    """Billable days = max(1, return - rental). Pick up Mon, return Wed = 2 days; same-day = 1 day."""
    return max(1, math.ceil((return_date - rental_date).days))


def quote(daily_rate: float, rental_date: date, return_date: date) -> dict:
    days = rental_days(rental_date, return_date)
    total = round(float(daily_rate) * days, 2)
    return {
        "daily_rate": round(float(daily_rate), 2),
        "days": days,
        "total_amount": total,
        "late_fee_per_day": round(float(daily_rate) * get_settings().late_fee_multiplier, 2),
        "formula": f"₹{float(daily_rate):,.2f} × {days} day{'s' if days != 1 else ''} = ₹{total:,.2f}",
    }


def booked_daily_rate(rental: dict) -> float:
    """The rate the customer actually booked at (survives later price changes)."""
    return float(rental["total_amount"]) / rental_days(rental["rental_date"], rental["return_date"])


def late_fee(daily_rate: float, scheduled_return: date, actual_return: date) -> tuple[int, float]:
    days_late = max(0, (actual_return - scheduled_return).days)
    fee = round(days_late * float(daily_rate) * get_settings().late_fee_multiplier, 2)
    return days_late, fee


def balance_due(rental: dict, paid: float) -> float:
    return round(max(0.0, float(rental["total_amount"]) + float(rental["late_fee"]) - float(paid)), 2)


def _transaction_ref(method: str) -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return f"SIM-{method.upper()}-" + "".join(secrets.choice(alphabet) for _ in range(8))


def record_payment(data: PaymentCreate) -> dict:
    with transaction() as conn:
        rental = rentals.lock(conn, data.rental_id)
        if rental is None:
            raise NotFound(f"Rental #{data.rental_id} not found")
        if rental["status"] == "cancelled":
            raise BusinessRuleViolation("Cannot take a payment for a cancelled rental")
        due = balance_due(rental, payments.sum_paid(conn, data.rental_id))
        if due <= 0:
            raise BusinessRuleViolation("This rental is already fully paid")
        if data.amount - due > 0.009:
            raise BusinessRuleViolation(f"Amount exceeds the balance due (₹{due:,.2f})", {"balance_due": due})
        pid = payments.insert(conn, rental_id=data.rental_id, amount=round(data.amount, 2),
                              method=data.payment_method, status=data.payment_status,
                              ref=_transaction_ref(data.payment_method))
        return payments.get(conn, pid)  # type: ignore[return-value]


def list_payments(rental_id: int | None = None, method: str | None = None) -> list[dict]:
    with read_only() as conn:
        return payments.list_payments(conn, rental_id=rental_id, method=method)


def invoice(rental_id: int) -> dict:
    with read_only() as conn:
        return build_invoice(conn, rental_id)


def build_invoice(conn: Connection, rental_id: int) -> dict:
    r = rentals.get(conn, rental_id)
    if r is None:
        raise NotFound(f"Rental #{rental_id} not found")
    c = customers.get(conn, r["customer_id"])
    v = vehicles.get(conn, r["vehicle_id"])
    pays = payments.list_payments(conn, rental_id=rental_id)
    days = rental_days(r["rental_date"], r["return_date"])
    rate = booked_daily_rate(r)
    items = [{
        "description": f"{v['brand']} {v['model']} ({v['plate_number']}) rental "
                       f"{r['rental_date'].isoformat()} → {r['return_date'].isoformat()}",
        "quantity": days, "unit": "day", "unit_price": round(rate, 2), "amount": float(r["total_amount"]),
    }]
    if float(r["late_fee"]) > 0 and r["actual_return_date"]:
        late_days = (r["actual_return_date"] - r["return_date"]).days
        items.append({"description": f"Late return fee ({late_days} day{'s' if late_days != 1 else ''} after due date)",
                      "quantity": late_days, "unit": "day",
                      "unit_price": round(float(r["late_fee"]) / max(late_days, 1), 2),
                      "amount": float(r["late_fee"])})
    total = round(float(r["total_amount"]) + float(r["late_fee"]), 2)
    paid = round(sum(float(p["amount"]) for p in pays if p["payment_status"] == "paid"), 2)
    return {
        "invoice_number": f"INV-{r['created_at'].year}-{rental_id:05d}",
        "issued_on": today().isoformat(),
        "status": r["status"],
        "rental": {"rental_id": rental_id, "rental_date": r["rental_date"], "return_date": r["return_date"],
                   "actual_return_date": r["actual_return_date"], "days": days},
        "customer": {"customer_id": c["customer_id"], "name": c["name"], "email": c["email"],
                     "phone": c["phone"], "address": c["address"]},
        "vehicle": {"vehicle_id": v["vehicle_id"], "brand": v["brand"], "model": v["model"],
                    "plate_number": v["plate_number"], "type": v["type"]},
        "line_items": items,
        "total": total,
        "amount_paid": paid,
        "balance_due": round(max(0.0, total - paid), 2),
        "payments": [{"payment_id": p["payment_id"], "amount": float(p["amount"]), "method": p["payment_method"],
                      "status": p["payment_status"], "date": p["payment_date"], "transaction_ref": p["transaction_ref"]}
                     for p in pays],
        "note": "Payments in this system are SIMULATED for demonstration. No real money was transferred.",
    }
