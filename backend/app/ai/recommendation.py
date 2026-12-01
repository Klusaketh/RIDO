"""AI Feature 2: Intelligent vehicle recommendation.

The ranking is a transparent, rule-based weighted score (NOT machine learning).
The LLM is used only to phrase a short explanation of the score; a template is used when it is unavailable.
"""
from datetime import date, timedelta
from pydantic import BaseModel, Field, model_validator
from ..repositories import vehicle_repository as vrepo, report_repository as report_repo
from ..schemas.models import VehicleType, Transmission
from . import llm_client

WEIGHTS = {"budget": 30, "seats": 20, "type": 20, "transmission": 10, "history": 10, "value": 10}


class RecommendationIn(BaseModel):
    budget_per_day: float | None = Field(default=None, gt=0, le=1_000_000)
    passengers: int | None = Field(default=None, ge=1, le=60)
    days: int = Field(default=1, ge=1, le=90)
    type: VehicleType | None = None
    transmission: Transmission | None = None
    date_from: date | None = None
    customer_id: int | None = None
    limit: int = Field(default=5, ge=1, le=10)

    @model_validator(mode="after")
    def at_least_one(self):
        if not any([self.budget_per_day, self.passengers, self.type, self.transmission]):
            raise ValueError("Provide at least one preference: budget, passengers, type or transmission")
        return self


def score_vehicle(v: dict, req: RecommendationIn, history: list[dict]) -> dict | None:
    """Return {score, breakdown, reasons} or None if the vehicle cannot satisfy a hard requirement (seats)."""
    rate = v["rental_rate"]
    seats = v["seating_capacity"]
    b: dict[str, float] = {}
    reasons: list[str] = []

    if req.passengers and seats < req.passengers:
        return None
    # seats (20): exact/one spare = full marks, drops as the vehicle gets oversized
    if req.passengers:
        spare = seats - req.passengers
        b["seats"] = max(WEIGHTS["seats"] - 3 * max(spare - 1, 0), 8)
        reasons.append(f"seats {seats} for {req.passengers} passengers")
    else:
        b["seats"] = WEIGHTS["seats"] / 2
    # budget (30): within budget = full marks; over budget loses points linearly to zero at +100%
    if req.budget_per_day:
        if rate <= req.budget_per_day:
            b["budget"] = WEIGHTS["budget"]
            reasons.append(f"₹{rate:,.0f}/day is within your ₹{req.budget_per_day:,.0f} budget")
        else:
            over = (rate - req.budget_per_day) / req.budget_per_day
            b["budget"] = max(0.0, WEIGHTS["budget"] * (1 - over))
            reasons.append(f"₹{rate - req.budget_per_day:,.0f}/day over budget")
    else:
        b["budget"] = WEIGHTS["budget"] / 2
    # type (20)
    if req.type:
        b["type"] = WEIGHTS["type"] if v["type"] == req.type else 0
        if v["type"] == req.type:
            reasons.append(f"it is a {v['type']}")
    else:
        b["type"] = WEIGHTS["type"] / 2
    # transmission (10)
    if req.transmission:
        b["transmission"] = WEIGHTS["transmission"] if v["transmission"] == req.transmission else 0
        if v["transmission"] == req.transmission:
            reasons.append(f"{v['transmission'].lower()} transmission as requested")
    else:
        b["transmission"] = WEIGHTS["transmission"] / 2
    # history (10): neutral half-score without history
    if history:
        n_type = sum(h["n"] for h in history if h["type"] == v["type"])
        n_brand = sum(h["n"] for h in history if h["brand"] == v["brand"])
        b["history"] = WEIGHTS["history"] if n_type else (5 if n_brand else 0)
        if n_type:
            reasons.append(f"customer has rented a {v['type']} {n_type} time(s) before")
    else:
        b["history"] = WEIGHTS["history"] / 2
    # value (10): cheaper relative to budget scores higher (only when within budget)
    if req.budget_per_day and rate <= req.budget_per_day:
        b["value"] = WEIGHTS["value"] * (1 - rate / req.budget_per_day)
    else:
        b["value"] = 0 if req.budget_per_day else WEIGHTS["value"] / 2
    breakdown = {k: round(val, 1) for k, val in b.items()}
    return {"score": round(sum(breakdown.values()), 1), "breakdown": breakdown, "reasons": reasons}


def _template_explanation(v: dict, s: dict, est: float, days: int) -> str:
    r = "; ".join(s["reasons"][:3]) or "balanced match for your preferences"
    return f"{v['brand']} {v['model']}: {r}. Estimated ₹{est:,.0f} for {days} day(s)."


class _Expl(BaseModel):
    explanations: list[dict]


EXPL_SYSTEM = """You explain vehicle recommendations to a rental customer. Use ONLY the facts provided (scores, reasons, prices).
Write one friendly sentence (max 30 words) per vehicle. Do not invent features. Return JSON:
{"explanations":[{"vehicle_id": <int>, "text": "<sentence>"}]}"""


def recommend(c, req: RecommendationIn, today: date | None = None) -> dict:
    today = today or date.today()
    d_from = req.date_from or today
    if d_from < today:
        d_from = today
    d_to = d_from + timedelta(days=req.days)
    # Candidates: only vehicles genuinely free for the whole requested window (bookings + maintenance checked in SQL).
    candidates = vrepo.list_vehicles(c, d_from=d_from, d_to=d_to)
    history = report_repo.customer_history(c, req.customer_id) if req.customer_id else []
    ranked = []
    for v in candidates:
        s = score_vehicle(v, req, history)
        if s is None:
            continue
        est = round(v["rental_rate"] * req.days, 2)
        ranked.append({"vehicle": v, **s, "estimated_total": est, "available": True})
    ranked.sort(key=lambda r: (-r["score"], r["vehicle"]["rental_rate"]))
    # Budget and vehicle type are hard requirements when stated; they are relaxed (and the response says so) only if nothing fits.
    def within_budget(r):
        return not req.budget_per_day or r["vehicle"]["rental_rate"] <= req.budget_per_day

    def type_ok(r):
        return not req.type or r["vehicle"]["type"] == req.type

    relax_note = None
    pool = [r for r in ranked if within_budget(r) and type_ok(r)]
    if not pool:
        pool = [r for r in ranked if type_ok(r)]
        if pool and req.budget_per_day:
            relax_note = (f"No {req.type or 'vehicle'} within ₹{req.budget_per_day:,.0f}/day is available for these dates; "
                          "showing the closest options above your budget.")
        elif not pool:
            pool = ranked
            relax_note = (f"No {req.type} is available for these dates; showing the best available alternatives." if req.type
                          else None)
    top = pool[: req.limit]

    mode = "rule_based"
    explanations: dict[int, str] = {}
    if top:
        facts = [{"vehicle_id": r["vehicle"]["vehicle_id"], "name": f"{r['vehicle']['brand']} {r['vehicle']['model']}",
                  "type": r["vehicle"]["type"], "rate_per_day": r["vehicle"]["rental_rate"], "score": r["score"],
                  "reasons": r["reasons"], "estimated_total": r["estimated_total"]} for r in top]
        out = llm_client.try_json(EXPL_SYSTEM, f"Customer wants: {req.model_dump(mode='json', exclude_none=True)}\nVehicles: {facts}", _Expl)
        if out:
            for e in out.explanations:
                try:
                    explanations[int(e["vehicle_id"])] = str(e["text"])[:300]
                except (KeyError, ValueError, TypeError):
                    continue
            if explanations:
                mode = "llm"
    results = []
    for r in top:
        v = r["vehicle"]
        results.append({
            "vehicle": {k: v[k] for k in ("vehicle_id", "brand", "model", "type", "rental_rate", "transmission",
                                          "seating_capacity", "fuel_type", "plate_number")},
            "match_score": r["score"], "score_breakdown": r["breakdown"], "max_scores": WEIGHTS,
            "estimated_total": r["estimated_total"], "days": req.days, "available": True,
            "date_from": d_from, "date_to": d_to,
            "explanation": explanations.get(v["vehicle_id"]) or _template_explanation(v, r, r["estimated_total"], req.days),
        })
    return {"mode": mode, "method": "Transparent weighted score out of 100 (rule-based, not machine learning)",
            "weights": WEIGHTS, "considered": len(candidates), "date_from": d_from, "date_to": d_to,
            "results": results,
            "note": relax_note or (None if results else "No available vehicle satisfies the passenger-capacity requirement for these dates.")}
