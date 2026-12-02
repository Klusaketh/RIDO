"""Aggregate queries for reports, dashboard and the AI services (which never write SQL themselves)."""
from datetime import date, timedelta

from sqlalchemy.engine import Connection

from app.repositories._base import fetch_all, fetch_one
from app.repositories.vehicle_repository import _FREE_CLAUSE


def summary(conn: Connection, today: date) -> dict:
    month_start = today.replace(day=1)
    return fetch_one(conn, f"""
        SELECT
          (SELECT COUNT(*) FROM vehicles)                                                    AS total_vehicles,
          (SELECT COUNT(*) FROM vehicles v WHERE {_FREE_CLAUSE})                             AS available_vehicles,
          (SELECT COUNT(*) FROM vehicles WHERE availability_status = 'Under Maintenance')     AS under_maintenance,
          (SELECT COUNT(*) FROM rentals WHERE status = 'ongoing')                            AS active_rentals,
          (SELECT COUNT(*) FROM rentals WHERE status = 'ongoing' AND return_date < :today)   AS overdue_rentals,
          (SELECT COUNT(*) FROM rentals WHERE status = 'reserved')                           AS upcoming_reservations,
          (SELECT COUNT(*) FROM rentals WHERE status = 'completed')                          AS completed_rentals,
          (SELECT COUNT(*) FROM rentals WHERE status = 'cancelled')                          AS cancelled_rentals,
          (SELECT COUNT(*) FROM customers)                                                   AS total_customers,
          (SELECT COALESCE(SUM(amount),0) FROM payments WHERE payment_status = 'paid')       AS total_revenue,
          (SELECT COALESCE(SUM(amount),0) FROM payments WHERE payment_status = 'paid'
              AND payment_date >= :month_start)                                              AS revenue_this_month,
          (SELECT COALESCE(SUM(GREATEST(r.total_amount + r.late_fee - COALESCE(p.paid,0), 0)),0)
             FROM rentals r LEFT JOIN (SELECT rental_id, SUM(amount) paid FROM payments
                                       WHERE payment_status='paid' GROUP BY rental_id) p USING (rental_id)
             WHERE r.status IN ('completed','ongoing'))                                      AS outstanding_amount,
          (SELECT COALESCE(SUM(cost),0) FROM maintenance)                                    AS maintenance_spend
    """, {"start": today, "end": today, "today": today, "month_start": month_start}) or {}


def revenue_trend(conn: Connection, today: date, months: int = 12) -> list[dict]:
    start = (today.replace(day=1) - timedelta(days=31 * (months - 1))).replace(day=1)
    return fetch_all(conn, """
        WITH m AS (
          SELECT generate_series(CAST(:start AS date), date_trunc('month', CAST(:today AS date))::date,
                                 interval '1 month')::date AS month
        )
        SELECT to_char(m.month, 'YYYY-MM') AS month,
               COALESCE((SELECT SUM(amount) FROM payments p WHERE p.payment_status = 'paid'
                         AND date_trunc('month', p.payment_date)::date = m.month), 0) AS revenue,
               (SELECT COUNT(*) FROM rentals r WHERE r.status <> 'cancelled'
                         AND date_trunc('month', r.rental_date)::date = m.month)        AS rentals
        FROM m ORDER BY m.month
    """, {"start": start, "today": today})


def most_rented(conn: Connection, limit: int = 10) -> list[dict]:
    return fetch_all(conn, """
        SELECT v.vehicle_id, v.brand, v.model, v.plate_number, v.type, v.rental_rate,
               COUNT(r.rental_id) AS rentals,
               COALESCE(SUM(r.total_amount + r.late_fee), 0) AS revenue,
               COALESCE(SUM(r.return_date - r.rental_date + 1), 0) AS days_booked
        FROM vehicles v JOIN rentals r ON r.vehicle_id = v.vehicle_id AND r.status <> 'cancelled'
        GROUP BY v.vehicle_id ORDER BY rentals DESC, revenue DESC LIMIT :limit
    """, {"limit": limit})


def top_customers(conn: Connection, limit: int = 10) -> list[dict]:
    return fetch_all(conn, """
        SELECT c.customer_id, c.name, c.email,
               COUNT(DISTINCT r.rental_id) FILTER (WHERE r.status <> 'cancelled') AS rentals,
               COALESCE((SELECT SUM(p.amount) FROM payments p JOIN rentals r2 ON r2.rental_id = p.rental_id
                         WHERE r2.customer_id = c.customer_id AND p.payment_status = 'paid'), 0) AS total_spent,
               MAX(r.rental_date) AS last_rental
        FROM customers c JOIN rentals r ON r.customer_id = c.customer_id
        GROUP BY c.customer_id ORDER BY total_spent DESC LIMIT :limit
    """, {"limit": limit})


def rentals_by_type(conn: Connection) -> list[dict]:
    return fetch_all(conn, """
        SELECT v.type, COUNT(r.rental_id) AS rentals, COALESCE(SUM(r.total_amount + r.late_fee),0) AS revenue,
               COUNT(DISTINCT v.vehicle_id) AS fleet_size
        FROM vehicles v LEFT JOIN rentals r ON r.vehicle_id = v.vehicle_id AND r.status <> 'cancelled'
        GROUP BY v.type ORDER BY rentals DESC
    """)


def payment_methods(conn: Connection) -> list[dict]:
    return fetch_all(conn, """
        SELECT payment_method AS method, COUNT(*) AS count, COALESCE(SUM(amount),0) AS amount
        FROM payments WHERE payment_status = 'paid' GROUP BY payment_method ORDER BY amount DESC
    """)


def maintenance_costs(conn: Connection, today: date, months: int = 12) -> dict:
    start = (today.replace(day=1) - timedelta(days=31 * (months - 1))).replace(day=1)
    by_month = fetch_all(conn, """
        SELECT to_char(date_trunc('month', service_date), 'YYYY-MM') AS month,
               SUM(cost) AS cost, COUNT(*) AS jobs
        FROM maintenance WHERE service_date >= :start AND service_date <= :today
        GROUP BY 1 ORDER BY 1
    """, {"start": start, "today": today})
    by_type = fetch_all(conn, """
        SELECT m.issue_type, SUM(m.cost) AS cost, COUNT(*) AS jobs FROM maintenance m
        GROUP BY m.issue_type ORDER BY cost DESC
    """)
    by_vehicle = fetch_all(conn, """
        SELECT v.vehicle_id, v.brand, v.model, v.plate_number, SUM(m.cost) AS cost, COUNT(*) AS jobs
        FROM maintenance m JOIN vehicles v ON v.vehicle_id = m.vehicle_id
        GROUP BY v.vehicle_id ORDER BY cost DESC LIMIT 10
    """)
    return {"by_month": by_month, "by_issue_type": by_type, "top_vehicles": by_vehicle}


def service_due(conn: Connection, today: date, horizon_days: int = 14) -> list[dict]:
    return fetch_all(conn, """
        SELECT vehicle_id, brand, model, plate_number, type, last_service_date, next_service_due,
               (next_service_due - CAST(:today AS date)) AS days_left
        FROM vehicles WHERE next_service_due IS NOT NULL AND next_service_due <= :limit_date
        ORDER BY next_service_due
    """, {"today": today, "limit_date": today + timedelta(days=horizon_days)})


def vehicle_utilisation(conn: Connection, today: date) -> list[dict]:
    """Per-vehicle booked-day utilisation over the last 30 and 90 days + demand signals for pricing."""
    return fetch_all(conn, """
        WITH w AS (SELECT CAST(:today AS date) - 30 AS s30, CAST(:today AS date) - 90 AS s90,
                          CAST(:today AS date) - 60 AS s60, CAST(:today AS date) - 1 AS e)
        SELECT v.vehicle_id, v.brand, v.model, v.plate_number, v.type, v.rental_rate, v.seating_capacity,
               v.transmission, v.availability_status,
               COALESCE(SUM(GREATEST(0, LEAST(r.return_date, w.e) - GREATEST(r.rental_date, w.s30) + 1)), 0) AS days_30,
               COALESCE(SUM(GREATEST(0, LEAST(r.return_date, w.e) - GREATEST(r.rental_date, w.s90) + 1)), 0) AS days_90,
               COUNT(r.rental_id) FILTER (WHERE r.rental_date > w.s30 AND r.rental_date <= w.e)  AS bookings_30,
               COUNT(r.rental_id) FILTER (WHERE r.rental_date > w.s60 AND r.rental_date <= w.s30) AS bookings_prev_30,
               COUNT(r.rental_id) FILTER (WHERE r.rental_date > w.s90 AND r.rental_date <= w.e)  AS bookings_90,
               COUNT(r.rental_id)                                                                AS bookings_all,
               COALESCE(AVG(r.return_date - r.rental_date + 1), 0)                               AS avg_duration,
               COUNT(r.rental_id) FILTER (WHERE r.status IN ('reserved','ongoing') AND r.return_date >= CAST(:today AS date)) AS upcoming
        FROM vehicles v CROSS JOIN w
        LEFT JOIN rentals r ON r.vehicle_id = v.vehicle_id AND r.status <> 'cancelled'
        GROUP BY v.vehicle_id, w.s30, w.s60, w.s90, w.e
        ORDER BY v.vehicle_id
    """, {"today": today})


def weekly_bookings(conn: Connection, today: date, weeks: int = 26) -> list[dict]:
    start = today - timedelta(days=7 * weeks)
    return fetch_all(conn, """
        SELECT to_char(date_trunc('week', r.rental_date), 'YYYY-MM-DD') AS week,
               COUNT(*) AS bookings, SUM(r.total_amount) AS booked_value
        FROM rentals r WHERE r.status <> 'cancelled' AND r.rental_date >= :start AND r.rental_date < :today
        GROUP BY 1 ORDER BY 1
    """, {"start": start, "today": today})


def recent_activity(conn: Connection, limit: int = 12) -> list[dict]:
    """What actually happened lately: bookings, returns, payments and workshop jobs."""
    return fetch_all(conn, """
        SELECT * FROM (
          SELECT 'booked' AS kind, r.rental_id AS ref, r.created_at AS at, c.name AS who,
                 v.brand || ' ' || v.model AS vehicle, r.total_amount AS amount
          FROM rentals r JOIN customers c USING (customer_id) JOIN vehicles v USING (vehicle_id)
          UNION ALL
          SELECT 'returned', r.rental_id, r.actual_return_date::timestamptz, c.name, v.brand || ' ' || v.model, NULLIF(r.late_fee, 0)
          FROM rentals r JOIN customers c USING (customer_id) JOIN vehicles v USING (vehicle_id)
          WHERE r.actual_return_date IS NOT NULL
          UNION ALL
          SELECT 'paid', p.rental_id, p.payment_date, c.name, v.brand || ' ' || v.model, p.amount
          FROM payments p JOIN rentals r USING (rental_id) JOIN customers c USING (customer_id) JOIN vehicles v USING (vehicle_id)
          WHERE p.payment_status = 'paid'
          UNION ALL
          SELECT 'maintenance', m.maintenance_id, m.service_date::timestamptz, m.description, v.brand || ' ' || v.model, NULLIF(m.cost, 0)
          FROM maintenance m JOIN vehicles v USING (vehicle_id) WHERE m.status <> 'scheduled'
        ) e WHERE at <= now() ORDER BY at DESC, ref DESC LIMIT :limit
    """, {"limit": limit})


def customer_activity(conn: Connection, today: date) -> dict:
    return fetch_one(conn, """
        SELECT
          (SELECT COUNT(*) FROM customers WHERE created_at >= CAST(:today AS date) - 30)              AS new_customers_30d,
          (SELECT COUNT(DISTINCT customer_id) FROM rentals WHERE rental_date >= CAST(:today AS date) - 90
              AND status <> 'cancelled')                                                             AS active_customers_90d,
          (SELECT COUNT(*) FROM (SELECT customer_id FROM rentals WHERE status <> 'cancelled'
              GROUP BY customer_id HAVING COUNT(*) > 1) t)                                           AS repeat_customers,
          (SELECT COUNT(DISTINCT customer_id) FROM rentals WHERE status <> 'cancelled')              AS customers_with_rentals,
          (SELECT COUNT(*) FROM rentals WHERE actual_return_date > return_date)                      AS late_returns,
          (SELECT COUNT(*) FROM rentals WHERE damage_reported)                                       AS damage_reports
    """, {"today": today}) or {}
