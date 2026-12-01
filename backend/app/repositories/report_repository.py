from datetime import date
from .base import rows, one, scalar
from .vehicle_repository import STATUS_EXPR


def summary(c) -> dict:
    return one(c, f"""SELECT
      (SELECT count(*) FROM vehicles) AS total_vehicles,
      (SELECT count(*) FROM vehicles v WHERE ({STATUS_EXPR})='Available') AS available_vehicles,
      (SELECT count(*) FROM vehicles v WHERE ({STATUS_EXPR})='Rented') AS rented_vehicles,
      (SELECT count(*) FROM vehicles v WHERE ({STATUS_EXPR})='Under Maintenance') AS maintenance_vehicles,
      (SELECT count(*) FROM rentals WHERE status='ongoing') AS active_rentals,
      (SELECT count(*) FROM rentals WHERE status='reserved') AS reserved_rentals,
      (SELECT count(*) FROM rentals WHERE status='completed') AS completed_rentals,
      (SELECT count(*) FROM rentals WHERE status='cancelled') AS cancelled_rentals,
      (SELECT count(*) FROM customers) AS total_customers,
      (SELECT COALESCE(sum(amount),0) FROM payments WHERE payment_status='paid') AS total_revenue,
      (SELECT COALESCE(sum(total_amount+late_fee),0) FROM rentals WHERE status IN ('ongoing','completed'))
        - (SELECT COALESCE(sum(p.amount),0) FROM payments p JOIN rentals r ON r.rental_id=p.rental_id
           WHERE p.payment_status='paid' AND r.status IN ('ongoing','completed')) AS outstanding_amount,
      (SELECT COALESCE(sum(cost),0) FROM maintenance WHERE status='completed') AS total_maintenance_cost""")


def revenue_trend(c, months: int = 12):
    return rows(c, """WITH m AS (SELECT date_trunc('month', CURRENT_DATE) - (g || ' month')::interval AS ms
                                 FROM generate_series(:n-1, 0, -1) g)
      SELECT to_char(m.ms,'YYYY-MM') AS month, to_char(m.ms,'Mon YY') AS label,
        COALESCE((SELECT sum(amount) FROM payments p WHERE p.payment_status='paid' AND date_trunc('month',p.payment_date)=m.ms),0) AS revenue,
        COALESCE((SELECT count(*) FROM rentals r WHERE r.status<>'cancelled' AND date_trunc('month',r.rental_date)=m.ms),0) AS bookings
      FROM m ORDER BY m.ms""", n=months)


def rentals_by_type(c):
    return rows(c, """SELECT v.type, count(*) AS rentals, COALESCE(sum(r.total_amount+r.late_fee),0) AS revenue
        FROM rentals r JOIN vehicles v ON v.vehicle_id=r.vehicle_id WHERE r.status<>'cancelled'
        GROUP BY v.type ORDER BY rentals DESC""")


def most_rented(c, limit=10):
    return rows(c, """SELECT v.vehicle_id, v.brand, v.model, v.plate_number, v.type, count(*) AS rentals,
        COALESCE(sum(r.total_amount+r.late_fee),0) AS revenue
        FROM rentals r JOIN vehicles v ON v.vehicle_id=r.vehicle_id WHERE r.status<>'cancelled'
        GROUP BY v.vehicle_id ORDER BY rentals DESC, revenue DESC LIMIT :l""", l=limit)


def top_customers(c, limit=10):
    return rows(c, """SELECT cu.customer_id, cu.name, cu.email, count(*) AS rentals,
        COALESCE(sum(r.total_amount+r.late_fee),0) AS total_spent
        FROM rentals r JOIN customers cu ON cu.customer_id=r.customer_id WHERE r.status<>'cancelled'
        GROUP BY cu.customer_id ORDER BY total_spent DESC LIMIT :l""", l=limit)


def maintenance_costs(c, months: int = 12):
    return rows(c, """WITH m AS (SELECT date_trunc('month', CURRENT_DATE) - (g || ' month')::interval AS ms
                                 FROM generate_series(:n-1, 0, -1) g)
      SELECT to_char(m.ms,'YYYY-MM') AS month, to_char(m.ms,'Mon YY') AS label,
        COALESCE((SELECT sum(cost) FROM maintenance mt WHERE mt.status='completed' AND date_trunc('month',mt.service_date)=m.ms),0) AS cost
      FROM m ORDER BY m.ms""", n=months)


def service_alerts(c, within_days: int = 14):
    return rows(c, """SELECT vehicle_id, brand, model, plate_number, last_service_date, next_service_due,
        CASE WHEN next_service_due IS NULL THEN NULL ELSE CURRENT_DATE - next_service_due END AS days_overdue
        FROM vehicles
        WHERE next_service_due IS NULL OR next_service_due <= CURRENT_DATE + :w
        ORDER BY next_service_due NULLS FIRST""", w=within_days)


def utilisation(c, days: int):
    """Per-vehicle rented days and booking count over the trailing window (cancelled excluded)."""
    return rows(c, """SELECT v.vehicle_id, v.brand, v.model, v.type, v.rental_rate, v.plate_number,
        COALESCE(SUM(GREATEST(0, LEAST(r.return_date, CURRENT_DATE) - GREATEST(r.rental_date, CURRENT_DATE - :d + 1) + 1)) FILTER (WHERE r.rental_id IS NOT NULL),0) AS rented_days,
        COUNT(r.rental_id) AS bookings
        FROM vehicles v LEFT JOIN rentals r ON r.vehicle_id=v.vehicle_id AND r.status<>'cancelled'
             AND r.rental_date <= CURRENT_DATE AND r.return_date >= CURRENT_DATE - :d + 1
        GROUP BY v.vehicle_id ORDER BY v.vehicle_id""", d=days)


def bookings_between(c, start: date, end: date, vehicle_type: str | None = None) -> int:
    return scalar(c, """SELECT count(*) FROM rentals r JOIN vehicles v ON v.vehicle_id=r.vehicle_id
        WHERE r.status<>'cancelled' AND r.rental_date >= :s AND r.rental_date < :e AND (CAST(:t AS text) IS NULL OR v.type=CAST(:t AS text))""",
                  s=start, e=end, t=vehicle_type)


def monthly_history(c):
    return rows(c, """SELECT to_char(date_trunc('month', r.rental_date),'YYYY-MM') AS month,
        count(*) AS bookings, COALESCE(sum(r.total_amount+r.late_fee),0) AS revenue
        FROM rentals r WHERE r.status<>'cancelled' AND r.rental_date < date_trunc('month', CURRENT_DATE)
        GROUP BY 1 ORDER BY 1""")


def customer_activity(c):
    return one(c, """SELECT
      (SELECT count(*) FROM customers WHERE created_at >= now() - interval '30 days') AS new_customers_30d,
      (SELECT count(DISTINCT customer_id) FROM rentals WHERE status<>'cancelled' AND rental_date >= CURRENT_DATE - 90) AS active_customers_90d,
      (SELECT count(*) FROM customers) AS total_customers,
      (SELECT count(*) FROM (SELECT customer_id FROM rentals WHERE status<>'cancelled' GROUP BY 1 HAVING count(*)>=3) x) AS repeat_customers""")


def late_and_damage_stats(c):
    return one(c, """SELECT
      count(*) FILTER (WHERE status='completed') AS completed,
      count(*) FILTER (WHERE status='completed' AND actual_return_date > return_date) AS late_returns,
      count(*) FILTER (WHERE damage_reported) AS damage_reports,
      count(*) FILTER (WHERE status='cancelled') AS cancellations,
      count(*) AS total FROM rentals""")


def type_demand(c, days: int = 90):
    return rows(c, """SELECT v.type, count(*) AS bookings
        FROM rentals r JOIN vehicles v ON v.vehicle_id=r.vehicle_id
        WHERE r.status<>'cancelled' AND r.rental_date >= CURRENT_DATE - :d GROUP BY v.type ORDER BY bookings DESC""", d=days)


def customer_history(c, customer_id: int):
    return rows(c, """SELECT v.type, v.brand, count(*) AS n FROM rentals r JOIN vehicles v ON v.vehicle_id=r.vehicle_id
        WHERE r.customer_id=:i AND r.status<>'cancelled' GROUP BY v.type, v.brand""", i=customer_id)


def rental_export(c):
    return rows(c, """SELECT r.rental_id, cu.name AS customer, v.brand||' '||v.model AS vehicle, v.plate_number,
        r.rental_date, r.return_date, r.actual_return_date, r.status, r.total_amount, r.late_fee,
        COALESCE((SELECT sum(amount) FROM payments p WHERE p.rental_id=r.rental_id AND p.payment_status='paid'),0) AS paid
        FROM rentals r JOIN customers cu ON cu.customer_id=r.customer_id JOIN vehicles v ON v.vehicle_id=r.vehicle_id
        ORDER BY r.rental_id""")


def one_first_rental_date(c):
    return scalar(c, "SELECT min(rental_date) FROM rentals WHERE status<>'cancelled'")


def service_risk(c):
    """Vehicles overdue/near due for service, with usage since the last recorded service."""
    return rows(c, """SELECT v.vehicle_id, v.brand, v.model, v.plate_number, v.last_service_date, v.next_service_due,
        CASE WHEN v.last_service_date IS NULL THEN NULL ELSE CURRENT_DATE - v.last_service_date END AS days_since_service,
        (SELECT count(*) FROM rentals r WHERE r.vehicle_id=v.vehicle_id AND r.status IN ('completed','ongoing')
            AND r.rental_date > COALESCE(v.last_service_date, DATE '1900-01-01')) AS rentals_since_service,
        (SELECT count(*) FROM maintenance m WHERE m.vehicle_id=v.vehicle_id AND m.issue_type='damage'
            AND m.service_date >= CURRENT_DATE - 180) AS damage_events_180d
        FROM vehicles v
        WHERE v.next_service_due IS NULL OR v.next_service_due <= CURRENT_DATE + 14
        ORDER BY v.next_service_due NULLS FIRST""")
