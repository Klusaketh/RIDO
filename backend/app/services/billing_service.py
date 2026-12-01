import uuid
from datetime import date
from ..core.errors import AppError, NotFound
from ..repositories import (rental_repository as rrepo, payment_repository as prepo,
                            customer_repository as crepo, vehicle_repository as vrepo)


def record_payment(c, rental_id: int, amount: float, method: str, payment_date: date | None) -> dict:
    rental = rrepo.lock(c, rental_id)
    if not rental:
        raise NotFound("Rental")
    if rental["status"] == "cancelled":
        raise AppError("Cannot record a payment against a cancelled rental", 409, "conflict")
    due = float(rental["total_amount"]) + float(rental["late_fee"])
    paid = prepo.paid_total(c, rental_id)
    outstanding = round(due - paid, 2)
    if amount > outstanding + 0.005:
        raise AppError(f"Amount exceeds outstanding balance of ₹{outstanding:,.2f}", 422, "validation_error")
    created = prepo.insert(c, dict(rental_id=rental_id, amount=round(amount, 2), payment_date=payment_date or date.today(),
                                   payment_method=method, payment_status="paid",
                                   transaction_ref="SIM-" + uuid.uuid4().hex[:10].upper()))
    return {"payment_id": created["payment_id"], "rental_id": rental_id, "amount": round(amount, 2),
            "outstanding_after": round(outstanding - amount, 2), "simulated": True}


def invoice(c, rental_id: int) -> dict:
    r = rrepo.get(c, rental_id)
    if not r:
        raise NotFound("Rental")
    customer = crepo.get(c, r["customer_id"])
    vehicle = vrepo.get(c, r["vehicle_id"])
    payments = prepo.list_payments(c, rental_id=rental_id)
    items = [{"description": f"{vehicle['brand']} {vehicle['model']} ({vehicle['plate_number']}) rental, "
                             f"{r['rental_date']} to {r['return_date']}",
              "quantity": r["days"], "unit_price": r["rental_rate"], "amount": r["total_amount"]}]
    if r["late_fee"] > 0:
        items.append({"description": "Late return fee", "quantity": 1, "unit_price": r["late_fee"], "amount": r["late_fee"]})
    total = round(r["total_amount"] + r["late_fee"], 2)
    paid = round(sum(p["amount"] for p in payments if p["payment_status"] == "paid"), 2)
    return {"invoice_number": f"INV-{rental_id:05d}", "issued_on": date.today(), "rental": r, "customer": customer,
            "vehicle": vehicle, "items": items, "total": total, "paid": paid,
            "balance": round(total - paid, 2) if r["status"] != "cancelled" else 0.0,
            "payments": payments, "note": "Payments in this demo are SIMULATED; no real transaction is processed."}
