import os
import uuid
from datetime import date, timedelta
from pathlib import Path

TEST_DB = os.environ.get("TEST_DATABASE_URL", "postgresql://rental:rental_dev@localhost:5432/rentaldb_test")
os.environ["DATABASE_URL"] = TEST_DB
os.environ["GEMINI_API_KEY"] = ""          # tests never call a real LLM
os.environ["JWT_SECRET"] = "test-secret-key-for-tests-only-0123456789"
os.environ["ADMIN_EMAIL"] = "admin@test.local"
os.environ["ADMIN_PASSWORD"] = "Test@12345"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402

from app.core.database import get_engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.ai import llm_client  # noqa: E402

SCHEMA = (Path(__file__).resolve().parents[2] / "database" / "schema.sql").read_text()


def _ensure_test_db():
    base = TEST_DB.rsplit("/", 1)[0] + "/postgres"
    name = TEST_DB.rsplit("/", 1)[1]
    eng = create_engine(base.replace("postgresql://", "postgresql+psycopg://"), isolation_level="AUTOCOMMIT")
    with eng.connect() as c:
        if not c.execute(text("SELECT 1 FROM pg_database WHERE datname=:n"), {"n": name}).first():
            c.execute(text(f'CREATE DATABASE "{name}"'))
    eng.dispose()


@pytest.fixture(scope="session", autouse=True)
def _db():
    _ensure_test_db()
    with get_engine().begin() as c:
        c.execute(text(SCHEMA))
        c.execute(text("INSERT INTO admins(email,password_hash) VALUES(:e,:p)"),
                  {"e": "admin@test.local", "p": hash_password("Test@12345")})
    yield


@pytest.fixture(autouse=True)
def _no_llm():
    llm_client.set_provider(None)
    yield
    llm_client.set_provider(None)


@pytest.fixture(scope="session")
def client(_db):
    return TestClient(app)


@pytest.fixture(scope="session")
def auth(client):
    r = client.post("/api/auth/login", json={"email": "admin@test.local", "password": "Test@12345"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def uid() -> str:
    return uuid.uuid4().hex[:8]


@pytest.fixture
def make_vehicle(client, auth):
    def _make(**kw):
        body = dict(plate_number=f"TS09{uid()[:6].upper()}", model="Creta", brand="Hyundai", type="SUV", rental_rate=2800,
                    transmission="Automatic", seating_capacity=5, fuel_type="Diesel")
        body.update(kw)
        r = client.post("/api/vehicles", json=body, headers=auth)
        assert r.status_code == 201, r.text
        return r.json()
    return _make


@pytest.fixture
def make_customer(client, auth):
    def _make(**kw):
        u = uid()
        body = dict(name="Test Customer", email=f"t{u}@example.com", phone="9876543210", driver_license=f"DL{u}9999", address="1 Test Road")
        body.update(kw)
        r = client.post("/api/customers", json=body, headers=auth)
        assert r.status_code == 201, r.text
        return r.json()
    return _make


def d(n: int) -> str:
    return (date.today() + timedelta(days=n)).isoformat()
