"""AI Feature 4 — Dynamic Pricing Intelligence (suggestions only, never auto-applied).

Deterministic rule-based adjustments from real booking data, capped at ±20%.
Gemini writes the plain-English reasoning. Applying a price is a separate,
admin-confirmed call: POST /api/vehicles/{id}/rate.
"""
from statistics import median

from app.ai.llm_client import LLMUnavailable, get_llm
from app.core.config import today
from app.core.database import read_only
from app.repositories import report_repository as reports
from app.schemas.ai import PricingNarratives, PricingRequest

CAP = 0.20


def _round_price(x: float, vtype: str) -> float:
    step = 10 if vtype in ("Bike", "Scooter") else 50
    return float(max(step, round(x / step) * step))


def analyse(rows: list[dict]) -> list[dict]:
    by_type: dict[str, list[dict]] = {}
    for r in rows:
        by_type.setdefault(r["type"], []).append(r)
    out = []
    for r in rows:
        peers = by_type[r["type"]]
        rate = float(r["rental_rate"])
        util30, util90 = float(r["days_30"]) / 30, float(r["days_90"]) / 90
        cat_util = sum(float(p["days_90"]) for p in peers) / (90 * len(peers))
        cat_median = median(float(p["rental_rate"]) for p in peers)
        cat_now = sum(int(p["bookings_30"]) for p in peers)
        cat_prev = sum(int(p["bookings_prev_30"]) for p in peers)
        trend = (cat_now - cat_prev) / max(1, cat_prev)
        factors: list[dict] = []

        def add(pct: float, why: str):
            factors.append({"adjustment_pct": pct, "reason": why})

        if util90 >= 0.75:
            add(8, f"Booked {util90:.0%} of the last 90 days — very high demand")
        elif util90 >= 0.6:
            add(5, f"Booked {util90:.0%} of the last 90 days — strong demand")
        elif util90 < 0.25:
            add(-8, f"Booked only {util90:.0%} of the last 90 days — mostly idle")
        elif util90 < 0.4:
            add(-4, f"Booked {util90:.0%} of the last 90 days — below healthy utilisation")
        if util90 - cat_util > 0.15:
            add(3, f"Out-performs other {r['type']}s ({cat_util:.0%} average utilisation)")
        elif cat_util - util90 > 0.15:
            add(-3, f"Under-performs other {r['type']}s ({cat_util:.0%} average utilisation)")
        if trend > 0.25 and cat_now >= 3:
            add(4, f"{r['type']} bookings up {trend:.0%} vs the previous 30 days")
        elif trend < -0.25 and cat_prev >= 3:
            add(-4, f"{r['type']} bookings down {abs(trend):.0%} vs the previous 30 days")
        if rate > 1.25 * cat_median and util90 < cat_util:
            add(-4, f"Priced {rate / cat_median - 1:.0%} above the {r['type']} median (₹{cat_median:,.0f}) with weaker demand")
        elif rate < 0.8 * cat_median and util90 > cat_util:
            add(4, f"Priced {1 - rate / cat_median:.0%} below the {r['type']} median (₹{cat_median:,.0f}) despite good demand")
        if int(r["upcoming"]) >= 2:
            add(2, f"{r['upcoming']} future bookings already on the calendar")
        pct = max(-CAP * 100, min(CAP * 100, sum(f["adjustment_pct"] for f in factors)))
        suggested = _round_price(rate * (1 + pct / 100), r["type"]) if factors else rate
        notes = []
        if float(r["avg_duration"]) >= 5:
            notes.append(f"Average rental is {float(r['avg_duration']):.1f} days — consider a weekly package rate.")
        n = int(r["bookings_90"])
        confidence = "high" if n >= 8 else "medium" if n >= 3 else "low"
        out.append({
            "vehicle_id": r["vehicle_id"], "name": f"{r['brand']} {r['model']}", "plate_number": r["plate_number"],
            "type": r["type"], "current_price": rate, "suggested_price": suggested,
            "difference_pct": round((suggested - rate) / rate * 100, 1),
            "utilisation_30d": round(util30, 3), "utilisation_90d": round(util90, 3),
            "category_utilisation_90d": round(cat_util, 3), "category_median_price": cat_median,
            "bookings_30d": int(r["bookings_30"]), "bookings_90d": n, "demand_trend_pct": round(trend * 100, 1),
            "factors": factors, "notes": notes, "confidence": confidence,
            "data_quality": f"{n} bookings in the last 90 days" + (" — too few for a reliable signal" if n < 3 else ""),
            "reasoning": "; ".join(f["reason"] for f in factors) + "." if factors
                         else "Demand and price are in line with similar vehicles; keep the current price.",
        })
    return out


def suggest(req: PricingRequest) -> dict:
    with read_only() as conn:
        rows = reports.vehicle_utilisation(conn, today())
    results = analyse(rows)                       # category stats use the whole fleet
    if req.vehicle_ids:
        results = [x for x in results if x["vehicle_id"] in set(req.vehicle_ids)]
    if req.vehicle_type:
        results = [x for x in results if x["type"] == req.vehicle_type]
    results.sort(key=lambda x: -abs(x["difference_pct"]))
    mode = "rule_based"
    llm = get_llm()
    changed = [x for x in results if x["difference_pct"] != 0][:15]
    if llm.available and changed:
        try:
            facts = [{k: x[k] for k in ("vehicle_id", "name", "type", "current_price", "suggested_price",
                                         "difference_pct", "utilisation_90d", "category_utilisation_90d",
                                         "category_median_price", "demand_trend_pct", "confidence", "factors")}
                     for x in changed]
            out = llm.generate_json(
                system="You are a pricing analyst for an Indian vehicle rental company. Explain each price "
                       "suggestion in 1-2 sentences for a manager, using ONLY the numbers given. Do not change "
                       "the suggested price. Mention confidence when it is low.",
                prompt=str(facts), schema=PricingNarratives)
            by_id = {i.vehicle_id: i.reasoning for i in out.items}
            for x in results:
                if x["vehicle_id"] in by_id:
                    x["reasoning"] = by_id[x["vehicle_id"]]
            mode = "ai"
        except LLMUnavailable:
            pass
    return {"mode": mode, "as_of": today(), "results": results,
            "method": "Rule-based adjustments from 30/90-day utilisation, category demand trend, price vs "
                      "category median and forward bookings; capped at ±20%. Suggestions are never applied "
                      "automatically."}
