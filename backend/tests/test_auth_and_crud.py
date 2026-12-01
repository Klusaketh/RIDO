from .conftest import d


def test_protected_endpoints_require_token(client):
    for path in ("/api/vehicles", "/api/customers", "/api/rentals", "/api/payments", "/api/reports/summary", "/api/ai/status"):
        assert client.get(path).status_code == 401, path


def test_login_success_and_failure(client):
    assert client.post("/api/auth/login", json={"email": "admin@test.local", "password": "wrong"}).status_code == 401
    r = client.post("/api/auth/login", json={"email": "admin@test.local", "password": "Test@12345"})
    assert r.status_code == 200 and r.json()["access_token"]
    assert client.get("/api/vehicles", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_health_is_public_and_reports_db(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["database"] is True


def test_vehicle_crud_and_validation(client, auth, make_vehicle):
    v = make_vehicle(model="Thar", rental_rate=3200)
    assert v["current_status"] == "Available"
    r = client.put(f"/api/vehicles/{v['vehicle_id']}", json={"rental_rate": 3300}, headers=auth)
    assert r.status_code == 200 and r.json()["rental_rate"] == 3300
    # duplicate plate -> 409, invalid rate -> 422
    dup = client.post("/api/vehicles", json={**v, "plate_number": v["plate_number"]}, headers=auth)
    assert dup.status_code == 409
    bad = client.post("/api/vehicles", json={**{k: v[k] for k in ("model", "brand", "type", "transmission", "seating_capacity")},
                                             "plate_number": "TS01ZZ9999", "rental_rate": -5}, headers=auth)
    assert bad.status_code == 422
    assert client.delete(f"/api/vehicles/{v['vehicle_id']}", headers=auth).status_code == 204
    assert client.get(f"/api/vehicles/{v['vehicle_id']}", headers=auth).status_code == 404


def test_customer_crud_unique_license(client, auth, make_customer):
    c1 = make_customer()
    dup = client.post("/api/customers", json={**c1, "email": "other@example.com"}, headers=auth)
    assert dup.status_code == 409
    r = client.put(f"/api/customers/{c1['customer_id']}", json={"phone": "9000000001"}, headers=auth)
    assert r.status_code == 200 and r.json()["phone"] == "9000000001"
    assert client.post("/api/customers", json={**c1, "email": "not-an-email", "driver_license": "XX12345"}, headers=auth).status_code == 422


def test_cannot_delete_vehicle_with_rental_history(client, auth, make_vehicle, make_customer):
    v, cu = make_vehicle(), make_customer()
    r = client.post("/api/rentals", json=dict(customer_id=cu["customer_id"], vehicle_id=v["vehicle_id"], rental_date=d(30), return_date=d(32)), headers=auth)
    assert r.status_code == 201
    assert client.delete(f"/api/vehicles/{v['vehicle_id']}", headers=auth).status_code == 409
    assert client.delete(f"/api/customers/{cu['customer_id']}", headers=auth).status_code == 409
