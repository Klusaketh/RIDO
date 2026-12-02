"""Customer portal: registration, role separation and isolation between customers."""
from datetime import timedelta

import pytest

from app.ai.rental_assistant import run_tool
from app.core.config import today
from app.main import app

T = today()


def d(n: int) -> str:
    return (T + timedelta(days=n)).isoformat()


def _register(client, n: int):
    return client.post("/api/auth/register", json={
        "name": f"Portal User {n}", "email": f"portal{n}@example.com", "phone": "+91 9000000100",
        "driver_license": f"TS09202500000{n}", "password": f"portal-pass-{n}"})


@pytest.fixture(scope="module")
def users(client):
    app.state.limiter.reset()
    out = []
    for n in (1, 2):
        r = _register(client, n)
        assert r.status_code == 201, r.text
        assert r.json()["role"] == "customer"
        out.append({"Authorization": f"Bearer {r.json()['access_token']}"})
    return out


@pytest.fixture(scope="module")
def booking(client, users):
    r = client.post("/api/portal/rentals", headers=users[0],
                    json={"vehicle_id": 1, "rental_date": d(0), "return_date": d(2), "customer_id": 2})
    assert r.status_code == 201, r.text
    return r.json()["rental"]


def test_login_and_duplicate_registration(client, users):
    ok = client.post("/api/auth/login", json={"email": "PORTAL1@example.com", "password": "portal-pass-1"})
    assert ok.status_code == 200 and ok.json()["role"] == "customer"
    assert client.post("/api/auth/login", json={"email": "portal1@example.com", "password": "nope"}).status_code == 401
    assert _register(client, 1).status_code == 409
    # an email created by staff, or an admin's email, can't be claimed by a stranger
    for email in ("asha@example.com", "ASHA@example.com", "admin@test.in"):
        r = client.post("/api/auth/register", json={"name": "Mallory", "email": email, "phone": "+91 9000000999",
                                                     "driver_license": "TS0920259999999", "password": "password-123"})
        assert r.status_code == 409, email
    # ...and a staff-created customer without a portal password can't sign in
    assert client.post("/api/auth/login", json={"email": "asha@example.com", "password": ""}).status_code == 422
    assert client.post("/api/auth/login", json={"email": "asha@example.com", "password": "x"}).status_code == 401


def test_every_admin_route_rejects_customer_tokens(client, users):
    """Walks the real route table, so a new admin route can't be forgotten."""
    public = {"/api/auth/login", "/api/auth/register", "/api/health"}
    checked = 0
    for route in app.routes:
        path = getattr(route, "path", "")
        if not path.startswith("/api/") or path in public or path.startswith("/api/portal"):
            continue
        url = path.replace("{vehicle_id}", "1").replace("{customer_id}", "1").replace("{rental_id}", "1") \
                  .replace("{maintenance_id}", "1")
        for method in route.methods - {"HEAD", "OPTIONS"}:
            r = client.request(method, url, headers=users[0], json={} if method != "GET" else None)
            assert r.status_code == 403, f"{method} {path} -> {r.status_code}"
            assert client.request(method, url).status_code == 401, f"{method} {path} without token"
            checked += 1
    assert checked > 30


def test_portal_rejects_admin_and_anonymous(client, auth):
    assert client.get("/api/portal/rentals").status_code == 401
    assert client.get("/api/portal/rentals", headers=auth).status_code == 403


def test_booking_belongs_to_token_owner_and_waits_for_staff(client, auth, users, booking):
    me = client.get("/api/portal/me", headers=users[0]).json()
    assert booking["customer_id"] == me["customer_id"]               # customer_id in the body was ignored
    assert booking["status"] == "reserved"                            # starts today, but staff hand over the keys
    assert client.post(f"/api/rentals/{booking['rental_id']}/start", headers=auth).json()["status"] == "ongoing"


def test_customers_cannot_see_or_touch_each_other(client, users, booking):
    rid = booking["rental_id"]
    assert rid in [r["rental_id"] for r in client.get("/api/portal/rentals", headers=users[0]).json()]
    assert client.get("/api/portal/rentals", headers=users[1]).json() == []
    assert client.get(f"/api/portal/rentals/{rid}/invoice", headers=users[0]).status_code == 200
    assert client.get(f"/api/portal/rentals/{rid}/invoice", headers=users[1]).status_code == 404
    assert client.post(f"/api/portal/rentals/{rid}/cancel", headers=users[1]).status_code == 404


def test_conflict_and_vehicle_list_hide_internal_data(client, users, booking):
    r = client.post("/api/portal/rentals", headers=users[1],
                    json={"vehicle_id": 1, "rental_date": d(1), "return_date": d(3)})
    assert r.status_code == 409 and r.json()["error"]["details"] == {}
    cars = client.get("/api/portal/vehicles", headers=users[1], params={"from": d(1), "to": d(3)}).json()
    assert cars and 1 not in [c["vehicle_id"] for c in cars]
    assert "plate_number" not in cars[0] and cars[0]["estimate"]["days"] == 2
    assert client.get("/api/portal/vehicles", headers=users[1], params={"from": d(-2), "to": d(1)}).status_code == 422
    assert client.get("/api/portal/vehicles", headers=users[1], params={"from": d(1), "to": d(200)}).status_code == 422


def test_reservation_limit_and_cancel(client, users):
    ids = []
    for i in range(3):
        r = client.post("/api/portal/rentals", headers=users[1],
                        json={"vehicle_id": 4, "rental_date": d(100 + i * 5), "return_date": d(101 + i * 5)})
        assert r.status_code == 201, r.text
        ids.append(r.json()["rental"]["rental_id"])
    body = {"vehicle_id": 4, "rental_date": d(140), "return_date": d(141)}
    assert client.post("/api/portal/rentals", headers=users[1], json=body).status_code == 422
    assert client.post(f"/api/portal/rentals/{ids[0]}/cancel", headers=users[1]).json()["status"] == "cancelled"
    assert client.post("/api/portal/rentals", headers=users[1], json=body).status_code == 201


def test_assistant_uses_token_identity(client, users, booking):
    me = client.get("/api/portal/me", headers=users[1]).json()["customer_id"]
    r = client.post("/api/portal/chat", headers=users[1], json={
        "customer_id": 1, "messages": [{"role": "user", "content": "hatchback for 2 days"}]})
    assert r.status_code == 200, r.text
    assert r.json()["draft"]["customer_id"] == me
    assert "plate_number" not in r.text
    # the tool layer the LLM uses: a made-up customer id is overridden and other people's bookings are hidden
    args = {"vehicle_id": 1, "start_date": d(1), "end_date": d(2)}
    assert "conflicts" in run_tool("check_availability", args)
    assert run_tool("check_availability", args, portal_customer=me) == {"vehicle_id": 1, "available": False}
    free = {"vehicle_id": 3, "start_date": d(70), "end_date": d(71), "customer_id": 1}
    assert run_tool("create_booking_draft", free, portal_customer=me)["draft"]["customer_id"] == me


def test_admin_grants_portal_access_and_no_hash_leaks(client, auth):
    assert client.post("/api/customers/1/portal-access", headers=auth, json={"password": "short"}).status_code == 422
    assert client.post("/api/customers/1/portal-access", headers=auth, json={"password": "desk-set-pass"}).status_code == 204
    r = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "desk-set-pass"})
    assert r.status_code == 200 and r.json()["name"] == "Asha Rao"
    for path in ("/api/customers", "/api/reports/export.csv?kind=customers"):
        body = client.get(path, headers=auth).text
        assert "password" not in body and "$2b$" not in body


INTERNAL = ("plate_number", "last_service_date", "next_service_due", "availability_status", "total_rentals", "created_at")


def test_portal_search_and_recommendations(client, auth, users, monkeypatch):
    s = client.post("/api/portal/search", headers=users[1], json={"query": "hatchback under 2000 for 5 people tomorrow"})
    assert s.status_code == 200 and s.json()["results"], s.text
    assert all(v["type"] == "Hatchback" and v["rental_rate"] <= 2000 for v in s.json()["results"])

    from app.services import portal_service
    seen = []
    real = portal_service.recommendation.recommend
    monkeypatch.setattr(portal_service.recommendation, "recommend", lambda req: seen.append(req.customer_id) or real(req))
    r = client.post("/api/portal/recommendations", headers=users[1],
                    json={"budget_per_day": 5000, "passengers": 4, "start_date": d(300), "customer_id": 1})
    assert r.status_code == 200 and r.json()["recommendations"], r.text
    me = client.get("/api/portal/me", headers=users[1]).json()["customer_id"]
    assert seen == [me]                                  # somebody else's id in the body is ignored
    for res in (s, r):
        assert not [k for k in INTERNAL if k in res.text]
    for path in ("search", "recommendations"):
        assert client.post(f"/api/portal/{path}", json={}).status_code == 401
        assert client.post(f"/api/portal/{path}", headers=auth, json={}).status_code == 403


def test_token_of_a_missing_account_means_sign_in_again(client):
    from app.core.security import create_access_token
    h = {"Authorization": f"Bearer {create_access_token(999999, 'gone@example.com', 'customer')[0]}"}
    assert client.get("/api/portal/rentals", headers=h).status_code == 401
    assert client.get("/api/portal/me", headers=h).status_code == 401
    r = client.post("/api/portal/recommendations", headers=h, json={"budget_per_day": 5000, "passengers": 2, "explain": False})
    assert r.status_code == 401 and "sign in again" in r.json()["error"]["message"]
    b = client.post("/api/portal/rentals", headers=h, json={"vehicle_id": 2, "rental_date": d(250), "return_date": d(251)})
    assert b.status_code == 401
