"""AI Feature 2 — Vehicle Recommendation.

Deterministic, transparent score out of 100 (computed here, not by the LLM):
  budget 30 | seats 20 | type 20 | transmission 10 | past rentals 10 | value for money 10
Gemini only writes the human explanation of the already-computed ranking.
"""
from datetime import timedelta

from app.ai.llm_client import LLMUnavailable, get_llm
from app.core.config import today
from app.core.database import read_only
from app.core.errors import NotFound
from app.repositories import customer_repository as customers
from app.schemas.ai import Explanations, RecommendationRequest
from app.services import availability_service, billing_service

RELATED = {"SUV": {"MUV", "Luxury"}, "MUV": {"SUV"}, "Sedan": {"Hatchback", "Luxury"},
           "Hatchback": {"Sedan"}, "Luxury": {"Sedan", "SUV"}, "Bike": {"Scooter"}, "Scooter": {"Bike"}}
TWO_WHEELERS = {"Bike", "Scooter"}


def score_vehicle(v: dict, req: RecommendationRequest, *, min_rate: float, max_rate: float,
                  type_pref: dict[str, int], rented_before: dict[int, int]) -> dict:
    rate = float(v["rental_rate"])
    b: dict[str, float] = {}
    # budget (30): full marks within budget, linear penalty up to 50% over
    over = (rate - req.budget_per_day) / req.budget_per_day
    b["budget"] = 30.0 if over <= 0 else max(0.0, 30.0 * (1 - over / 0.5))
    # seats (20): best when it fits the group snugly; oversize vehicles lose a little
    extra = v["seating_capacity"] - req.passengers
    b["seats"] = 20.0 if extra <= 1 else max(8.0, 20.0 - 3.0 * (extra - 1))
    # type (20)
    if req.vehicle_type:
        b["type"] = 20.0 if v["type"] == req.vehicle_type else (10.0 if v["type"] in RELATED.get(req.vehicle_type, ()) else 0.0)
    else:
        b["type"] = 15.0
    # transmission (10)
    b["transmission"] = 10.0 if not req.transmission or v["transmission"] == req.transmission else 0.0
    # past rentals (10): share of the customer's rentals in this type + bonus for a car they rented without issues
    if type_pref:
        share = type_pref.get(v["type"], 0) / max(1, sum(type_pref.values()))
        b["history"] = min(10.0, 7.0 * share + (3.0 if v["vehicle_id"] in rented_before else 0.0))
    else:
        b["history"] = 5.0
    # value for money (10): cheaper among the eligible set scores higher
    b["value"] = 10.0 if max_rate == min_rate else 10.0 * (max_rate - rate) / (max_rate - min_rate)
    b = {k: round(x, 1) for k, x in b.items()}
    return {"score": round(sum(b.values())), "breakdown": b}


def _reason(v: dict, req: RecommendationRequest, s: dict) -> str:
    rate = float(v["rental_rate"])
    bits = [f"{v['brand']} {v['model']} seats {v['seating_capacity']} for your {req.passengers} passenger(s)"]
    bits.append(f"₹{rate:,.0f}/day is {'within' if rate <= req.budget_per_day else 'above'} your ₹{req.budget_per_day:,.0f} budget")
    if req.vehicle_type:
        bits.append("matches the requested type" if v["type"] == req.vehicle_type else f"is a {v['type']} (close alternative)")
    if req.transmission:
        bits.append(f"{v['transmission'].lower()} transmission")
    if s["breakdown"]["history"] >= 7:
        bits.append("similar to past rentals")
    return "; ".join(bits) + "."


def recommend(req: RecommendationRequest, top_n: int | None = None) -> dict:
    t = today()
    start = max(req.start_date or t, t)
    end = start + timedelta(days=req.duration_days)
    type_pref: dict[str, int] = {}
    rented_before: dict[int, int] = {}
    if req.customer_id:
        with read_only() as conn:
            if customers.get(conn, req.customer_id) is None:
                raise NotFound(f"Customer #{req.customer_id} not found")
            type_pref = customers.type_preferences(conn, req.customer_id)
            rented_before = customers.vehicles_rented(conn, req.customer_id)

    # Hard constraints: genuinely free for the dates, enough seats, not wildly over budget.
    pool = availability_service.search(start=start, end=end, min_seats=req.passengers,
                                       max_rate=req.budget_per_day * 1.5, limit=500)
    if req.passengers > 2:
        pool = [v for v in pool if v["type"] not in TWO_WHEELERS]
    if not pool:
        return {"mode": "rule_based", "period": {"start": start, "end": end}, "recommendations": [],
                "summary": "No vehicle is free for those dates within 150% of the budget with enough seats.",
                "criteria": CRITERIA}
    rates = [float(v["rental_rate"]) for v in pool]
    scored = []
    for v in pool:
        s = score_vehicle(v, req, min_rate=min(rates), max_rate=max(rates), type_pref=type_pref,
                          rented_before=rented_before)
        scored.append({"vehicle": v, "match_score": s["score"], "breakdown": s["breakdown"],
                       "estimate": billing_service.quote(v["rental_rate"], start, end),
                       "availability": "Available for the whole period", "explanation": _reason(v, req, s)})
    # An explicitly requested type always ranks first; related types are shown only as alternatives after it.
    scored.sort(key=lambda x: (req.vehicle_type is not None and x["vehicle"]["type"] != req.vehicle_type,
                               -x["match_score"], float(x["vehicle"]["rental_rate"])))
    top = scored[:top_n or req.top_n]

    mode, summary = "rule_based", (f"Top pick: {top[0]['vehicle']['brand']} {top[0]['vehicle']['model']} "
                                   f"with a {top[0]['match_score']}/100 match.")
    llm = get_llm()
    if llm.available and req.explain:
        try:
            facts = [{"vehicle_id": x["vehicle"]["vehicle_id"], "name": f"{x['vehicle']['brand']} {x['vehicle']['model']}",
                      "type": x["vehicle"]["type"], "seats": x["vehicle"]["seating_capacity"],
                      "transmission": x["vehicle"]["transmission"], "rate_per_day": float(x["vehicle"]["rental_rate"]),
                      "total": x["estimate"]["total_amount"], "score": x["match_score"], "breakdown": x["breakdown"]}
                     for x in top]
            out = llm.generate_json(
                system="You explain vehicle recommendations for a rental desk in India. Use ONLY the facts given; "
                       "the scores are already computed, do not change them. One or two friendly sentences per "
                       "vehicle, mention concrete prices written like ₹1,400. Then a one-sentence overall summary.",
                prompt=f"Customer request: {req.model_dump(mode='json')}\nRanked vehicles: {facts}",
                schema=Explanations)
            by_id = {i.vehicle_id: i.explanation for i in out.items}
            for x in top:
                if x["vehicle"]["vehicle_id"] in by_id:
                    x["explanation"] = by_id[x["vehicle"]["vehicle_id"]]
            mode, summary = "ai", out.summary
        except LLMUnavailable:
            pass
    return {"mode": mode, "period": {"start": start, "end": end}, "recommendations": top,
            "summary": summary, "criteria": CRITERIA, "considered": len(pool)}


CRITERIA = {"budget": 30, "seats": 20, "type": 20, "transmission": 10, "history": 10, "value": 10}
