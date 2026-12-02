"""Removes ONLY the records created by smoke_test.py and portal_test.py (matched by their fixed naming patterns).

    cd backend && python ../e2e/cleanup.py        # uses DATABASE_URL, like the app
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy import text  # noqa: E402

from app.core.database import transaction  # noqa: E402
from app.services.availability_service import recompute_status  # noqa: E402

CUSTOMERS = r"SELECT customer_id FROM customers WHERE email ~ '^(portal-e2e-|e2e)[0-9]{4}@example\.com$'"
VEHICLES = r"SELECT vehicle_id FROM vehicles WHERE plate_number ~ '^TS09QA[0-9]{4}$' AND model ~ '^Punch E2E[0-9]{4}$'"
RENTALS = f"SELECT rental_id FROM rentals WHERE customer_id IN ({CUSTOMERS})"

with transaction() as c:
    touched = [r[0] for r in c.execute(text(f"SELECT DISTINCT vehicle_id FROM rentals WHERE rental_id IN ({RENTALS})"))]
    counts = {}
    counts["payments"] = c.execute(text(f"DELETE FROM payments WHERE rental_id IN ({RENTALS})")).rowcount
    counts["rentals"] = c.execute(text(f"DELETE FROM rentals WHERE customer_id IN ({CUSTOMERS})")).rowcount
    counts["vehicles"] = c.execute(text(f"DELETE FROM vehicles WHERE vehicle_id IN ({VEHICLES})")).rowcount
    counts["customers"] = c.execute(text(f"DELETE FROM customers WHERE customer_id IN ({CUSTOMERS})")).rowcount
    for vid in touched:
        if c.execute(text("SELECT 1 FROM vehicles WHERE vehicle_id = :v"), {"v": vid}).first():
            recompute_status(c, vid)
    left = {t: c.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
            for t in ("vehicles", "customers", "rentals", "payments", "maintenance", "customer_accounts")}
print("removed", counts)
print("remaining", left)
