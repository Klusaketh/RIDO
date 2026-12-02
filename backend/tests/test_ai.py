from datetime import date
from pydantic import ValidationError
import pytest
from app.ai import llm_client, nlp_rules
from app.ai.pricing import compute_suggestion, CAP_PCT
from app.ai.recommendation import RecommendationIn, score_vehicle
from app.ai.smart_search import SearchFilters
from .conftest import d

TODAY = date(2026, 12, 1)  # a Tuesday


# ---------- deterministic NL parsing
def test_parse_price_type_transmission():
    p = nlp_rules.parse("Show available automatic cars under ₹2,000.", TODAY)
    assert p["max_price"] == 2000 and p["transmission"] == "Automatic" and p["vehicle_class"] == "car"


def test_parse_five_people_three_days():
    p = nlp_rules.parse("I need an SUV for five people for three days under ₹3,000 per day.", TODAY)
    assert p["type"] == "SUV" and p["min_seats"] == 5 and p["days"] == 3 and p["max_price"] == 3000


def test_parse_relative_dates():
    assert nlp_rules.parse("Find SUVs for tomorrow", TODAY)["date_from"] == date(2026, 12, 2)
    w = nlp_rules.parse("cars available for the next weekend", TODAY)
    assert (w["date_from"], w["date_to"]) == (date(2026, 12, 5), date(2026, 12, 6))
    e = nlp_rules.parse("a bike from 10 Dec to 12 Dec", TODAY)
    assert (e["date_from"], e["date_to"]) == (date(2026, 12, 10), date(2026, 12, 12))


def test_filters_validation_rejects_bad_values():
    with pytest.raises(ValidationError):
        SearchFilters(type="Spaceship")
    with pytest.raises(ValidationError):
        SearchFilters(max_price=-5)
    with pytest.raises(ValidationError):
        SearchFilters(date_from=date(2026, 12, 5), date_to=date(2026, 12, 1))


# ---------- smart search end to end (no LLM key -> rule-based)
def test_smart_search_runs_real_query(client, auth, make_vehicle):
    v = make_vehicle(model="Nexon", brand="Tata", type="SUV", rental_rate=1999, transmission="Automatic", seating_capacity=5)
    r = client.post("/api/ai/search", json={"query": "automatic SUV under 2000"}, headers=auth).json()
    assert r["mode"] == "rule_based" and r["filters"]["type"] == "SUV" and r["filters"]["max_price"] == 2000
    assert v["vehicle_id"] in [x["vehicle_id"] for x in r["results"]]
    assert all(x["rental_rate"] <= 2000 and x["transmission"] == "Automatic" for x in r["results"])


def test_smart_search_respects_availability(client, auth, make_vehicle, make_customer):
    v, cu = make_vehicle(model="Harrier", rental_rate=1777, seating_capacity=7), make_customer()
    client.post("/api/rentals", json=dict(customer_id=cu["customer_id"], vehicle_id=v["vehicle_id"], rental_date=d(400), return_date=d(403)), headers=auth)
    r = client.post("/api/ai/search", json={"query": f"harrier from {d(401)} to {d(402)}"}, headers=auth).json()
    assert v["vehicle_id"] not in [x["vehicle_id"] for x in r["results"]]


# ---------- LLM path with an injected fake provider, and graceful fallback
class FakeProvider:
    def __init__(self, payload=None, fail=False):
        self.payload, self.fail = payload, fail

    def generate_json(self, system, prompt, schema):
        if self.fail:
            raise llm_client.LLMUnavailable("down")
        return schema.model_validate(self.payload)

    def chat_with_tools(self, system, messages, tools):
        if self.fail:
            raise llm_client.LLMUnavailable("down")
        by = {t.__name__: t for t in tools}
        found = by["search_vehicles"](vehicle_type="SUV", min_seats=5, date_from="", date_to="")
        vid = found["vehicles"][0]["vehicle_id"]
        by["create_booking_draft"](vehicle_id=vid, date_from=d(500), date_to=d(503))
        return "I found an SUV. Press Book to confirm."


def test_llm_filters_are_validated_and_used(client, auth):
    llm_client.set_provider(FakeProvider({"type": "Sedan", "max_price": 2500}))
    r = client.post("/api/ai/search", json={"query": "anything"}, headers=auth).json()
    assert r["mode"] == "llm" and r["filters"]["type"] == "Sedan"
    assert all(x["type"] == "Sedan" and x["rental_rate"] <= 2500 for x in r["results"])


def test_invalid_llm_output_falls_back_to_rules(client, auth):
    llm_client.set_provider(FakeProvider({"type": "Spaceship"}))   # fails schema validation inside the provider contract
    class Bad(FakeProvider):
        def generate_json(self, system, prompt, schema):
            raise llm_client.LLMUnavailable("invalid model output")
    llm_client.set_provider(Bad())
    r = client.post("/api/ai/search", json={"query": "SUV under 3000"}, headers=auth)
    assert r.status_code == 200 and r.json()["mode"] == "rule_based" and r.json()["filters"]["type"] == "SUV"


def test_assistant_tools_create_draft_not_booking(client, auth, make_vehicle):
    make_vehicle(rental_rate=1500, seating_capacity=5)
    before = len(client.get("/api/rentals", headers=auth).json())
    llm_client.set_provider(FakeProvider())
    r = client.post("/api/ai/chat", json={"messages": [{"role": "user", "content": "need an SUV"}]}, headers=auth).json()
    assert r["mode"] == "llm" and r["booking_draft"]["draft"] is True and r["vehicles"]
    assert [t["tool"] for t in r["tool_calls"]] == ["search_vehicles", "create_booking_draft"]
    assert len(client.get("/api/rentals", headers=auth).json()) == before     # nothing was booked


def test_assistant_falls_back_when_llm_down(client, auth, make_vehicle):
    make_vehicle(model="Fallbackmobile", rental_rate=1800, seating_capacity=5, type="SUV")
    llm_client.set_provider(FakeProvider(fail=True))
    r = client.post("/api/ai/chat", json={"messages": [{"role": "user", "content": "I need an SUV for five people for three days under ₹3,000 per day."}]}, headers=auth).json()
    assert r["mode"] == "rule_based" and "offline" in r["notice"].lower()
    assert r["booking_draft"] and r["booking_draft"]["days"] == 3 and r["vehicles"]


def test_assistant_asks_for_details_when_request_is_vague(client, auth):
    r = client.post("/api/ai/chat", json={"messages": [{"role": "user", "content": "hello"}]}, headers=auth).json()
    assert r["booking_draft"] is None and "passengers" in r["reply"].lower()


def test_chat_input_validation(client, auth):
    assert client.post("/api/ai/chat", json={"messages": []}, headers=auth).status_code == 422
    assert client.post("/api/ai/chat", json={"messages": [{"role": "assistant", "content": "hi"}]}, headers=auth).status_code == 422


# ---------- recommendation scoring
V = dict(vehicle_id=1, brand="Hyundai", model="Creta", type="SUV", rental_rate=2800, transmission="Automatic", seating_capacity=5)


def test_score_is_transparent_and_bounded():
    s = score_vehicle(V, RecommendationIn(budget_per_day=3000, passengers=5, type="SUV", transmission="Automatic"), [])
    assert 0 <= s["score"] <= 100 and abs(sum(s["breakdown"].values()) - s["score"]) < 0.11
    assert s["breakdown"]["seats"] == 20 and s["breakdown"]["budget"] == 30 and s["breakdown"]["type"] == 20 and s["breakdown"]["transmission"] == 10


def test_vehicle_too_small_is_excluded():
    assert score_vehicle(V, RecommendationIn(passengers=7), []) is None


def test_over_budget_scores_lower_and_history_helps():
    cheap = score_vehicle(V, RecommendationIn(budget_per_day=3000, passengers=5), [])
    over = score_vehicle(V, RecommendationIn(budget_per_day=2000, passengers=5), [])
    assert over["breakdown"]["budget"] < cheap["breakdown"]["budget"]
    hist = score_vehicle(V, RecommendationIn(budget_per_day=3000, passengers=5), [{"type": "SUV", "brand": "Kia", "n": 2}])
    assert hist["breakdown"]["history"] == 10 > cheap["breakdown"]["history"]


def test_recommendation_endpoint_hard_filters_and_availability(client, auth, make_vehicle, make_customer):
    ok = make_vehicle(model="Recom1", type="SUV", rental_rate=2100, seating_capacity=6)
    pricey = make_vehicle(model="Recom2", type="SUV", rental_rate=9000, seating_capacity=6)
    r = client.post("/api/ai/recommendations", json={"budget_per_day": 2500, "passengers": 6, "days": 2, "type": "SUV", "date_from": d(600)}, headers=auth).json()
    ids = [x["vehicle"]["vehicle_id"] for x in r["results"]]
    assert ok["vehicle_id"] in ids and pricey["vehicle_id"] not in ids
    item = next(x for x in r["results"] if x["vehicle"]["vehicle_id"] == ok["vehicle_id"])
    assert item["estimated_total"] == 4200 and item["available"] and item["explanation"] and item["score_breakdown"]
    assert client.post("/api/ai/recommendations", json={}, headers=auth).status_code == 422


# ---------- pricing
def test_pricing_signal_is_capped_and_directional():
    hi = compute_suggestion(2000, util30=0.95, cat_util30=0.2, trend=0.9, median_rate=1800)
    lo = compute_suggestion(2000, util30=0.0, cat_util30=0.8, trend=-0.9, median_rate=1800)
    assert hi["pct"] == CAP_PCT and lo["pct"] == -CAP_PCT
    assert compute_suggestion(2000, 0.3, 0.3, 0.0, 2000)["pct"] == 0


def test_pricing_endpoint_never_changes_rates(client, auth, make_vehicle):
    v = make_vehicle(rental_rate=2222)
    r = client.post("/api/ai/pricing", json={"vehicle_id": v["vehicle_id"], "days": 8}, headers=auth).json()
    it = r["results"][0]
    assert it["current_rate"] == 2222 and it["requires_admin_approval"] is True and it["reasoning"] and it["confidence"]["level"] in ("low", "medium", "high")
    assert abs(it["pct_change"]) <= 20 and it["quote"]["days"] == 8
    assert client.get(f"/api/vehicles/{v['vehicle_id']}", headers=auth).json()["rental_rate"] == 2222   # unchanged
    assert client.post(f"/api/vehicles/{v['vehicle_id']}/rate", json={"rental_rate": 2400}, headers=auth).json()["rental_rate"] == 2400
    assert client.post("/api/ai/pricing", json={"vehicle_id": 99999999}, headers=auth).status_code == 404


# ---------- business insights
def test_business_insights_use_database_aggregates(client, auth):
    r = client.get("/api/ai/business-insights", headers=auth).json()
    assert r["mode"] == "rule_based" and r["report"]["summary"] and r["report"]["recommendations"]
    assert r["aggregates"]["summary"]["total_vehicles"] >= 1 and "maintenance_risk" in r["aggregates"]
    assert "not machine-learning" in r["disclaimer"].lower()


def test_business_insights_llm_output_is_schema_validated(client, auth):
    class P(FakeProvider):
        pass
    llm_client.set_provider(FakeProvider({"summary": "S", "insights": [{"title": "T", "detail": "D", "type": "info"}], "recommendations": ["R"]}))
    r = client.get("/api/ai/business-insights", headers=auth).json()
    assert r["mode"] == "llm" and r["report"]["insights"][0]["title"] == "T"


def test_assistant_says_when_budget_was_relaxed(client, auth, make_vehicle):
    make_vehicle(model="PriceyOnly", type="Luxury", rental_rate=9500, seating_capacity=5)
    r = client.post("/api/ai/chat", json={"messages": [{"role": "user", "content": f"luxury car for 2 people under ₹1,000 per day from {d(700)} to {d(702)}"}]}, headers=auth).json()
    assert r["vehicles"] and "above your budget" in r["reply"]
