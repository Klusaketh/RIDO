from .base import rows, one, execute

SELECT = """SELECT r.*, cu.name AS customer_name, v.model AS vehicle_model, v.brand AS vehicle_brand,
       v.plate_number, v.type AS vehicle_type, v.rental_rate,
       GREATEST(r.return_date - r.rental_date, 1) AS days,
       COALESCE((SELECT sum(p.amount) FROM payments p WHERE p.rental_id=r.rental_id AND p.payment_status='paid'),0) AS paid_amount
       FROM rentals r JOIN customers cu ON cu.customer_id=r.customer_id JOIN vehicles v ON v.vehicle_id=r.vehicle_id"""


def sync_statuses(c):
    """Reserved rentals whose start date has arrived become ongoing."""
    execute(c, "UPDATE rentals SET status='ongoing' WHERE status='reserved' AND rental_date <= CURRENT_DATE")


def list_rentals(c, status=None, customer_id=None, vehicle_id=None, limit=500):
    where, p = ["1=1"], {"lim": limit}
    if status: where.append("r.status=:s"); p["s"] = status
    if customer_id: where.append("r.customer_id=:cid"); p["cid"] = customer_id
    if vehicle_id: where.append("r.vehicle_id=:vid"); p["vid"] = vehicle_id
    return rows(c, f"{SELECT} WHERE {' AND '.join(where)} ORDER BY r.rental_date DESC, r.rental_id DESC LIMIT :lim", **p)


def get(c, rental_id: int):
    return one(c, f"{SELECT} WHERE r.rental_id=:i", i=rental_id)


def lock(c, rental_id: int):
    return one(c, "SELECT * FROM rentals WHERE rental_id=:i FOR UPDATE", i=rental_id)


def insert(c, d: dict):
    return one(c, """INSERT INTO rentals(customer_id,vehicle_id,rental_date,return_date,total_amount,status)
        VALUES(:customer_id,:vehicle_id,:rental_date,:return_date,:total_amount,:status) RETURNING rental_id""", **d)


def mark_returned(c, rental_id: int, actual_return, late_fee, damage_reported, damage_notes):
    execute(c, """UPDATE rentals SET status='completed', actual_return_date=:a, late_fee=:l,
                  damage_reported=:d, damage_notes=:n WHERE rental_id=:i""",
            a=actual_return, l=late_fee, d=damage_reported, n=damage_notes, i=rental_id)


def mark_cancelled(c, rental_id: int):
    execute(c, "UPDATE rentals SET status='cancelled' WHERE rental_id=:i", i=rental_id)
