from .base import rows, one, execute


def list_customers(c, q=None):
    sql = """SELECT cu.*, COALESCE(s.n,0) AS rental_count, COALESCE(s.spent,0) AS total_billed
             FROM customers cu LEFT JOIN (
               SELECT customer_id, count(*) n, sum(total_amount+late_fee) spent FROM rentals WHERE status<>'cancelled' GROUP BY customer_id) s
             ON s.customer_id=cu.customer_id {w} ORDER BY cu.customer_id DESC"""
    if q:
        return rows(c, sql.format(w="WHERE cu.name ILIKE :q OR cu.email ILIKE :q OR cu.phone ILIKE :q"), q=f"%{q}%")
    return rows(c, sql.format(w=""))


def get(c, customer_id: int):
    return one(c, "SELECT * FROM customers WHERE customer_id=:i", i=customer_id)


def insert(c, d: dict):
    return one(c, """INSERT INTO customers(name,email,phone,driver_license,address)
                     VALUES(:name,:email,:phone,:driver_license,:address) RETURNING customer_id""", **d)


def update(c, customer_id: int, d: dict):
    if d:
        sets = ", ".join(f"{k}=:{k}" for k in d)
        execute(c, f"UPDATE customers SET {sets} WHERE customer_id=:_id", _id=customer_id, **d)


def delete(c, customer_id: int):
    return execute(c, "DELETE FROM customers WHERE customer_id=:i", i=customer_id)
