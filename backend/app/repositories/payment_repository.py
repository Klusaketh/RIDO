from .base import rows, one, scalar


def insert(c, d: dict):
    return one(c, """INSERT INTO payments(rental_id,amount,payment_date,payment_method,payment_status,transaction_ref)
        VALUES(:rental_id,:amount,:payment_date,:payment_method,:payment_status,:transaction_ref) RETURNING payment_id""", **d)


def list_payments(c, rental_id=None, limit=500):
    where, p = "", {"lim": limit}
    if rental_id:
        where, p["rid"] = "WHERE p.rental_id=:rid", rental_id
    return rows(c, f"""SELECT p.*, cu.name AS customer_name, v.model AS vehicle_model
        FROM payments p JOIN rentals r ON r.rental_id=p.rental_id
        JOIN customers cu ON cu.customer_id=r.customer_id JOIN vehicles v ON v.vehicle_id=r.vehicle_id
        {where} ORDER BY p.payment_date DESC, p.payment_id DESC LIMIT :lim""", **p)


def paid_total(c, rental_id: int) -> float:
    return scalar(c, "SELECT COALESCE(sum(amount),0) FROM payments WHERE rental_id=:i AND payment_status='paid'", i=rental_id)
