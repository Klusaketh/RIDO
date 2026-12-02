import os
from pathlib import Path

from dotenv import dotenv_values

# Point the app at the disposable test database BEFORE importing it.
_env = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or _env["TEST_DATABASE_URL"]
os.environ["GEMINI_API_KEY"] = ""                      # tests always exercise the rule-based fallback
os.environ.setdefault("JWT_SECRET", _env.get("JWT_SECRET") or "x" * 40)
os.environ["ADMIN_EMAIL"] = "admin@test.in"
os.environ["ADMIN_PASSWORD"] = "test-password-123"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core.database import get_engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402

SCHEMA = (Path(__file__).resolve().parents[2] / "database" / "schema.sql").read_text(encoding="utf-8")


@pytest.fixture(scope="session", autouse=True)
def database():
    with get_engine().begin() as c:
        c.exec_driver_sql(SCHEMA)
        c.exec_driver_sql("TRUNCATE payments, maintenance, rentals, customer_accounts, customers, vehicles, admins RESTART IDENTITY CASCADE")
        c.execute(text("INSERT INTO admins (email, password_hash) VALUES ('admin@test.in', :h)"),
                  {"h": hash_password("test-password-123")})
        c.exec_driver_sql("""
            INSERT INTO customers (name, email, phone, driver_license, address) VALUES
              ('Asha Rao', 'asha@example.com', '+91 9000000001', 'TS0920190000001', 'Hyderabad'),
              ('Ravi Kumar', 'ravi@example.com', '+91 9000000002', 'TS0920190000002', 'Hyderabad');
            INSERT INTO vehicles (plate_number, brand, model, type, rental_rate, transmission, seating_capacity, fuel_type) VALUES
              ('TS09AA0001', 'Hyundai', 'Creta', 'SUV', 3000, 'Automatic', 5, 'Diesel'),
              ('TS09AA0002', 'Maruti Suzuki', 'Swift', 'Hatchback', 1500, 'Manual', 5, 'Petrol'),
              ('TS09AA0003', 'Toyota', 'Innova', 'MUV', 4500, 'Manual', 7, 'Diesel'),
              ('TS09AA0004', 'Honda', 'Activa', 'Scooter', 400, 'Automatic', 2, 'Petrol');
        """)
    yield


@pytest.fixture(scope="session")
def client():
    return TestClient(app)


@pytest.fixture(scope="session")
def auth(client):
    r = client.post("/api/auth/login", json={"email": "admin@test.in", "password": "test-password-123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
