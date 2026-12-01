import threading
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from app.main import app
from .conftest import d


def book(client, auth, cu, v, a, b):
    return client.post("/api/rentals", json=dict(customer_id=cu["customer_id"], vehicle_id=v["vehicle_id"], rental_date=d(a), return_date=d(b)), headers=auth)


def test_rental_amount_is_rate_times_days(client, auth, make_vehicle, make_customer):
    v, cu = make_vehicle(rental_rate=2500), make_customer()
    r = book(client, auth, cu, v, 40, 43)
    assert r.status_code == 201
    body = r.json()
    assert body["days"] == 3 and body["total_amount"] == 7500 and body["status"] == "reserved"


def test_same_day_rental_is_billed_one_day(client, auth, make_vehicle, make_customer):
    v, cu = make_vehicle(rental_rate=1000), make_customer()
    r = book(client, auth, cu, v, 50, 50)
    assert r.status_code == 201 and r.json()["days"] == 1 and r.json()["total_amount"] == 1000


def test_overlapping_booking_is_rejected(client, auth, make_vehicle, make_customer):
    v, c1, c2 = make_vehicle(), make_customer(), make_customer()
    assert book(client, auth, c1, v, 60, 64).status_code == 201
    for a, b in [(60, 64), (62, 66), (58, 60), (64, 68), (61, 62)]:   # includes touching the return day (inclusive)
        r = book(client, auth, c2, v, a, b)
        assert r.status_code == 409, (a, b, r.text)
        assert "already booked" in r.json()["message"]
    assert book(client, auth, c2, v, 65, 67).status_code == 201       # back-to-back after return day is fine


def test_cancel_frees_the_dates(client, auth, make_vehicle, make_customer):
    v, c1, c2 = make_vehicle(), make_customer(), make_customer()
    r1 = book(client, auth, c1, v, 70, 73).json()
    assert book(client, auth, c2, v, 71, 72).status_code == 409
    assert client.post(f"/api/rentals/{r1['rental_id']}/cancel", headers=auth).json()["status"] == "cancelled"
    assert book(client, auth, c2, v, 71, 72).status_code == 201


def test_past_dates_and_bad_ranges_rejected(client, auth, make_vehicle, make_customer):
    v, cu = make_vehicle(), make_customer()
    assert book(client, auth, cu, v, -3, 2).status_code == 422
    assert book(client, auth, cu, v, 10, 8).status_code == 422
    assert client.post("/api/rentals", json=dict(customer_id=999999, vehicle_id=v["vehicle_id"], rental_date=d(5), return_date=d(6)), headers=auth).status_code == 404


def test_maintenance_blocks_booking(client, auth, make_vehicle, make_customer):
    v, cu = make_vehicle(), make_customer()
    m = client.post("/api/maintenance", json=dict(vehicle_id=v["vehicle_id"], service_date=d(80), description="Brake overhaul", cost=5000, status="scheduled", issue_type="repair"), headers=auth)
    assert m.status_code == 201
    r = book(client, auth, cu, v, 79, 82)
    assert r.status_code == 409 and "maintenance" in r.json()["message"].lower()
    assert book(client, auth, cu, v, 90, 92).status_code == 201


def test_availability_filter_excludes_booked_vehicles(client, auth, make_vehicle, make_customer):
    v, cu = make_vehicle(), make_customer()
    assert book(client, auth, cu, v, 100, 103).status_code == 201
    free = client.get(f"/api/vehicles?from={d(101)}&to={d(102)}", headers=auth).json()
    assert v["vehicle_id"] not in [x["vehicle_id"] for x in free]
    free = client.get(f"/api/vehicles?from={d(110)}&to={d(112)}", headers=auth).json()
    assert v["vehicle_id"] in [x["vehicle_id"] for x in free]
    av = client.get(f"/api/vehicles/{v['vehicle_id']}/availability?from={d(101)}&to={d(102)}", headers=auth).json()
    assert av["available"] is False and "already booked" in av["reason"]


def test_return_vehicle_updates_status_late_fee_and_availability(client, auth, make_vehicle, make_customer):
    v, cu = make_vehicle(rental_rate=2000), make_customer()
    r = book(client, auth, cu, v, 0, 2).json()                       # starts today -> ongoing
    assert r["status"] == "ongoing"
    assert client.get(f"/api/vehicles/{v['vehicle_id']}", headers=auth).json()["current_status"] == "Rented"
    ret = client.post(f"/api/rentals/{r['rental_id']}/return", json={"actual_return_date": d(4)}, headers=auth)
    assert ret.status_code == 200
    out = ret.json()
    assert out["status"] == "completed" and out["late_fee"] == 4000     # 2 days late x 2000
    assert client.get(f"/api/vehicles/{v['vehicle_id']}", headers=auth).json()["current_status"] == "Available"
    assert client.post(f"/api/rentals/{r['rental_id']}/return", headers=auth).status_code == 409   # cannot return twice


def test_return_with_damage_creates_maintenance_record(client, auth, make_vehicle, make_customer):
    v, cu = make_vehicle(), make_customer()
    r = book(client, auth, cu, v, 0, 1).json()
    client.post(f"/api/rentals/{r['rental_id']}/return", json={"damage_reported": True, "damage_notes": "Rear bumper dent"}, headers=auth)
    recs = client.get(f"/api/maintenance?vehicle_id={v['vehicle_id']}", headers=auth).json()
    assert any(m["issue_type"] == "damage" and "bumper" in m["description"] for m in recs)


def test_payments_invoice_and_balance(client, auth, make_vehicle, make_customer):
    v, cu = make_vehicle(rental_rate=1000), make_customer()
    r = book(client, auth, cu, v, 120, 123).json()                   # total 3000
    p1 = client.post("/api/payments", json=dict(rental_id=r["rental_id"], amount=1000, payment_method="UPI"), headers=auth)
    assert p1.status_code == 201 and p1.json()["simulated"] is True and p1.json()["outstanding_after"] == 2000
    assert client.post("/api/payments", json=dict(rental_id=r["rental_id"], amount=5000, payment_method="Card"), headers=auth).status_code == 422
    assert client.post("/api/payments", json=dict(rental_id=r["rental_id"], amount=10, payment_method="Bitcoin"), headers=auth).status_code == 422
    inv = client.get(f"/api/rentals/{r['rental_id']}/invoice", headers=auth).json()
    assert inv["total"] == 3000 and inv["paid"] == 1000 and inv["balance"] == 2000 and inv["invoice_number"].startswith("INV-")
    client.post("/api/payments", json=dict(rental_id=r["rental_id"], amount=2000, payment_method="Cash"), headers=auth)
    assert client.get(f"/api/rentals/{r['rental_id']}/invoice", headers=auth).json()["balance"] == 0
    client.post(f"/api/rentals/{r['rental_id']}/cancel", headers=auth)
    assert client.post("/api/payments", json=dict(rental_id=r["rental_id"], amount=1, payment_method="Cash"), headers=auth).status_code == 409


def test_concurrent_bookings_exactly_one_wins(client, auth, make_vehicle, make_customer):
    """Two customers try to book the same vehicle for overlapping dates at the same instant."""
    v, c1, c2 = make_vehicle(), make_customer(), make_customer()
    barrier = threading.Barrier(2)

    def attempt(cu):
        local = TestClient(app)
        barrier.wait()
        return local.post("/api/rentals", json=dict(customer_id=cu["customer_id"], vehicle_id=v["vehicle_id"], rental_date=d(200), return_date=d(204)), headers=auth).status_code

    with ThreadPoolExecutor(2) as ex:
        codes = sorted(ex.map(attempt, [c1, c2]))
    assert codes == [201, 409], codes


def test_database_exclusion_constraint_blocks_even_raw_inserts(client, auth, make_vehicle, make_customer):
    """Defence in depth: bypass the service layer and insert directly; the DB itself must refuse the overlap."""
    import pytest
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError
    from app.core.database import get_engine
    v, cu = make_vehicle(), make_customer()
    assert book(client, auth, cu, v, 300, 304).status_code == 201
    with pytest.raises(IntegrityError):
        with get_engine().begin() as c:
            c.execute(text("INSERT INTO rentals(customer_id,vehicle_id,rental_date,return_date,total_amount,status) "
                           "VALUES(:c,:v,CURRENT_DATE+302,CURRENT_DATE+306,1,'reserved')"), {"c": cu["customer_id"], "v": v["vehicle_id"]})


def test_reports_reflect_real_data(client, auth):
    s = client.get("/api/reports/summary", headers=auth).json()
    assert s["total_vehicles"] >= 1 and s["total_revenue"] >= 0
    assert len(client.get("/api/reports/revenue-trend", headers=auth).json()) == 12
    csv = client.get("/api/reports/export.csv", headers=auth)
    assert csv.status_code == 200 and csv.text.startswith("rental_id,")
