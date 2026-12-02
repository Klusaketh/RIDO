import threading
from datetime import date, timedelta

from sqlalchemy import text

from app.ai.recommendation import score_vehicle
from app.ai.smart_search import rule_parse
from app.core.config import today
from app.core.database import get_engine
from app.schemas.ai import RecommendationRequest, SearchFilters
from app.services.billing_service import late_fee, quote, rental_days

T = today()


def d(n: int) -> str:
    return (T + timedelta(days=n)).isoformat()


# ---------------------------------------------------------------- pure rules
def test_rental_days_and_cost():
    assert rental_days(date(2026, 1, 1), date(2026, 1, 1)) == 1          # same day = 1 day minimum
    assert rental_days(date(2026, 1, 1), date(2026, 1, 4)) == 3
    q = quote(1900, date(2026, 1, 1), date(2026, 1, 4))
    assert q["total_amount"] == 5700 and q["days"] == 3


def test_late_fee():
    assert late_fee(2000, date(2026, 1, 5), date(2026, 1, 5)) == (0, 0)
    assert late_fee(2000, date(2026, 1, 5), date(2026, 1, 7)) == (2, 4000)
    assert late_fee(2000, date(2026, 1, 5), date(2026, 1, 3)) == (0, 0)  # early return, no fee


def test_recommendation_score_is_transparent():
    req = RecommendationRequest(budget_per_day=3000, passengers=5, duration_days=3, vehicle_type="SUV",
                                transmission="Automatic")
    suv = {"vehicle_id": 1, "rental_rate": 2800, "seating_capacity": 5, "type": "SUV", "transmission": "Automatic"}
    hatch = {"vehicle_id": 2, "rental_rate": 1500, "seating_capacity": 5, "type": "Hatchback", "transmission": "Manual"}
    kw = dict(min_rate=1500, max_rate=2800, type_pref={}, rented_before={})
    s1, s2 = score_vehicle(suv, req, **kw), score_vehicle(hatch, req, **kw)
    assert s1["score"] > s2["score"]
    assert set(s1["breakdown"]) == {"budget", "seats", "type", "transmission", "history", "value"}
    assert s1["score"] == round(sum(s1["breakdown"].values()))
    assert s1["score"] <= 100


def test_smart_search_rule_parser():
    f = rule_parse("Show available automatic SUVs under ₹3,000 for 5 people tomorrow for 2 days")
    assert f.vehicle_types == ["SUV"] and f.max_daily_rate == 3000 and f.min_seats == 5
    assert f.transmission == "Automatic" and f.date_phrase == "tomorrow" and f.duration_days == 2
    assert rule_parse("cheap cars").vehicle_types == ["Hatchback", "Sedan", "SUV", "MUV", "Luxury"]


def test_search_filter_validation_rejects_bad_llm_output():
    import pytest
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        SearchFilters(vehicle_types=["Truck"])
    with pytest.raises(ValidationError):
        SearchFilters(max_daily_rate=-5)
    with pytest.raises(ValidationError):
        SearchFilters(min_seats=500)


# ------------------------------------------------------------------- API flows
def test_requires_auth(client):
    assert client.get("/api/vehicles").status_code == 401
    assert client.post("/api/auth/login", json={"email": "admin@test.in", "password": "wrong"}).status_code == 401


def test_booking_overlap_and_maintenance_conflicts(client, auth):
    r = client.post("/api/rentals", headers=auth, json={"customer_id": 1, "vehicle_id": 1,
                                                         "rental_date": d(10), "return_date": d(13)})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["calculation"]["total_amount"] == 9000 and body["rental"]["status"] == "reserved"
    clash = client.post("/api/rentals", headers=auth, json={"customer_id": 2, "vehicle_id": 1,
                                                             "rental_date": d(12), "return_date": d(15)})
    assert clash.status_code == 409 and clash.json()["error"]["code"] == "booking_conflict"
    ok = client.post("/api/rentals", headers=auth, json={"customer_id": 2, "vehicle_id": 1,
                                                          "rental_date": d(14), "return_date": d(15)})
    assert ok.status_code == 201
    m = client.post("/api/maintenance", headers=auth, json={"vehicle_id": 2, "service_date": d(20),
                                                             "description": "Periodic service", "cost": 2000})
    assert m.status_code == 201
    blocked = client.post("/api/rentals", headers=auth, json={"customer_id": 1, "vehicle_id": 2,
                                                               "rental_date": d(19), "return_date": d(21)})
    assert blocked.status_code == 409
    cancel = client.post(f"/api/rentals/{body['rental']['rental_id']}/cancel", headers=auth)
    assert cancel.status_code == 200
    again = client.post("/api/rentals", headers=auth, json={"customer_id": 2, "vehicle_id": 1,
                                                             "rental_date": d(11), "return_date": d(12)})
    assert again.status_code == 201                      # cancelled booking freed the dates


def test_concurrent_bookings_exactly_one_wins(client, auth):
    results = []
    barrier = threading.Barrier(5)

    def book(cid):
        barrier.wait()
        r = client.post("/api/rentals", headers=auth, json={"customer_id": cid, "vehicle_id": 3,
                                                             "rental_date": d(30), "return_date": d(33)})
        results.append(r.status_code)

    threads = [threading.Thread(target=book, args=(1 + i % 2,)) for i in range(5)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(results) == [201, 409, 409, 409, 409], results


def test_database_constraint_blocks_overlap_even_without_service():
    import pytest
    from sqlalchemy.exc import IntegrityError
    with pytest.raises(IntegrityError) as e:
        with get_engine().begin() as c:
            for _ in range(2):
                c.execute(text("""INSERT INTO rentals (customer_id, vehicle_id, rental_date, return_date, total_amount, status)
                                  VALUES (1, 4, :s, :e, 800, 'reserved')"""), {"s": T + timedelta(days=60), "e": T + timedelta(days=62)})
    assert e.value.orig.sqlstate == "23P01"


def test_return_flow_late_fee_payment_and_availability(client, auth):
    with get_engine().begin() as c:
        rid = c.execute(text("""INSERT INTO rentals (customer_id, vehicle_id, rental_date, return_date, total_amount, status)
                                VALUES (2, 2, :s, :e, 4500, 'ongoing') RETURNING rental_id"""),
                        {"s": T - timedelta(days=5), "e": T - timedelta(days=2)}).scalar()
        c.execute(text("UPDATE vehicles SET availability_status='Rented' WHERE vehicle_id=2"))
    r = client.post(f"/api/rentals/{rid}/return", headers=auth, json={"damage_reported": True, "damage_notes": "Scratch"})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["days_late"] == 2 and out["late_fee"] == 3000          # 2 days x ₹1,500 booked rate
    assert out["rental"]["status"] == "completed" and out["damage_maintenance_id"]
    assert out["vehicle_status"] == "Under Maintenance"                 # damage inspection scheduled today
    assert client.post(f"/api/rentals/{rid}/return", headers=auth, json={}).status_code == 422
    p = client.post("/api/payments", headers=auth, json={"rental_id": rid, "amount": 7500, "payment_method": "UPI"})
    assert p.status_code == 201 and p.json()["transaction_ref"].startswith("SIM-UPI-")
    over = client.post("/api/payments", headers=auth, json={"rental_id": rid, "amount": 1, "payment_method": "Cash"})
    assert over.status_code == 422
    inv = client.get(f"/api/rentals/{rid}/invoice", headers=auth).json()
    assert inv["total"] == 7500 and inv["balance_due"] == 0 and len(inv["line_items"]) == 2


def test_ai_endpoints_fall_back_without_api_key(client, auth):
    s = client.post("/api/ai/search", headers=auth, json={"query": "automatic SUV under 3500 for 5 people"})
    assert s.status_code == 200 and s.json()["mode"] == "rule_based"
    assert all(v["type"] == "SUV" and v["rental_rate"] <= 3500 for v in s.json()["results"])
    rec = client.post("/api/ai/recommendations", headers=auth, json={"budget_per_day": 5000, "passengers": 6})
    assert rec.status_code == 200 and rec.json()["recommendations"][0]["vehicle"]["seating_capacity"] >= 6
    assert client.post("/api/ai/pricing", headers=auth, json={}).json()["mode"] == "rule_based"
    bi = client.get("/api/ai/business-insights", headers=auth).json()
    assert bi["mode"] == "rule_based" and bi["insights"]
    chat = client.post("/api/ai/chat", headers=auth, json={"messages": [{"role": "user", "content": "SUV for 5 people for 2 days"}]})
    assert chat.status_code == 200 and chat.json()["mode"] == "rule_based"


def test_pricing_never_changes_rate_without_confirmation(client, auth):
    assert client.post("/api/vehicles/1/rate", headers=auth, json={"rental_rate": 3300, "confirm": False}).status_code == 422
    assert client.patch("/api/vehicles/1", headers=auth, json={"rental_rate": 1}).status_code == 422
    ok = client.post("/api/vehicles/1/rate", headers=auth, json={"rental_rate": 3300, "confirm": True})
    assert ok.status_code == 200 and ok.json()["previous_rate"] == 3000


def test_lists_carry_server_side_prices_and_rankings(client, auth):
    rows = client.get("/api/vehicles", headers=auth, params={"from": d(300), "to": d(303)}).json()
    e = rows[0]["estimate"]
    assert e["days"] == 3 and e["total_amount"] == rows[0]["rental_rate"] * 3 and e["late_fee_per_day"] == rows[0]["rental_rate"]
    assert client.get("/api/vehicles", headers=auth).json()[0]["estimate"] is None
    body = {"budget_per_day": 100000, "passengers": 1, "start_date": d(300), "explain": False, "top_n": 50}
    assert len(client.post("/api/ai/recommendations", headers=auth, json=body).json()["recommendations"]) == len(rows)


def test_dashboard_activity_is_real_and_in_order(client, auth):
    out = client.get("/api/reports/dashboard", headers=auth).json()
    at = [e["at"] for e in out["recent_activity"]]
    assert at and at == sorted(at, reverse=True)
    assert {e["kind"] for e in out["recent_activity"]} <= {"booked", "returned", "paid", "maintenance"}
    assert out["most_rented"] and len(out["recent_bookings"]) <= 7
