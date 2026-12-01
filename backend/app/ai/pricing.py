"""AI Feature 4: Dynamic pricing suggestions.

Deterministic, explainable rule-based pricing signals (utilisation vs category, demand trend, rate vs category median),
capped at +/-20%. The LLM only rewrites the reasoning in friendly language. Suggestions NEVER change prices automatically:
an admin must apply one via POST /api/vehicles/{id}/rate.
"""
from datetime import date, timedelta
from statistics import median
from pydantic import BaseModel
from ..repositories import report_repository as repo, vehicle_repository as vrepo
from ..core.errors import NotFound
from . import llm_client

CAP_PCT = 20.0


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def compute_suggestion(rate: float, util30: float, cat_util30: float, trend: float, median_rate: float) -> dict:
    """Pure function: returns pct change plus the contribution of each signal (testable, transparent)."""
    util_term = 35 * (util30 - cat_util30)           # +/-0.3 gap -> +/-10.5%
    trend_term = 12 * _clamp(trend, -0.5, 0.5)       # demand trend -> +/-6%
    ratio = rate / median_rate if median_rate else 1
    pos_term = -3.0 if ratio > 1.15 else (3.0 if ratio < 0.87 else 0.0)
    pct = _clamp(util_term + trend_term + pos_term, -CAP_PCT, CAP_PCT)
    return {"pct": round(pct, 1), "terms": {"utilisation_vs_category": round(util_term, 1),
                                            "category_demand_trend": round(trend_term, 1),
                                            "rate_vs_category_median": pos_term}}


def _confidence(bookings_90: int, history_days: int) -> dict:
    if history_days < 60:
        level, why = "low", f"only {history_days} days of rental history"
    elif bookings_90 >= 8:
        level, why = "high", f"{bookings_90} bookings in the last 90 days"
    elif bookings_90 >= 3:
        level, why = "medium", f"{bookings_90} bookings in the last 90 days"
    else:
        level, why = "low", f"only {bookings_90} bookings in the last 90 days"
    return {"level": level, "basis": why}


class _Reasons(BaseModel):
    reasons: list[dict]


SYSTEM = """You write short, factual pricing rationales for a vehicle rental manager. Use ONLY the numbers provided.
One sentence (max 35 words) per vehicle. Do not promise outcomes. Return JSON: {"reasons":[{"vehicle_id": <int>, "text": "<sentence>"}]}"""


def _template_reason(it: dict) -> str:
    s = it["signals"]
    if it["action"] == "hold":
        return (f"Utilisation ({s['utilisation_30d']:.0%}) is in line with similar vehicles ({s['category_utilisation_30d']:.0%}); keep the current rate.")
    direction = "above" if s["utilisation_30d"] > s["category_utilisation_30d"] else "below"
    trend = "rising" if s["category_demand_trend_pct"] > 5 else ("falling" if s["category_demand_trend_pct"] < -5 else "steady")
    verb = "raising" if it["action"] == "increase" else "lowering"
    return (f"30-day utilisation is {s['utilisation_30d']:.0%} ({direction} the {s['category_utilisation_30d']:.0%} average for similar vehicles) "
            f"and category demand is {trend}; {verb} the rate by {abs(it['pct_change']):.1f}% is suggested.")


def pricing_suggestions(c, vehicle_id: int | None = None, days: int | None = None, today: date | None = None) -> dict:
    today = today or date.today()
    vehicles = vrepo.list_vehicles(c)
    if vehicle_id and not any(v["vehicle_id"] == vehicle_id for v in vehicles):
        raise NotFound("Vehicle")
    u30 = {u["vehicle_id"]: u for u in repo.utilisation(c, 30)}
    u90 = {u["vehicle_id"]: u for u in repo.utilisation(c, 90)}
    first = repo.one_first_rental_date(c)
    history_days = (today - first).days if first else 0

    by_type: dict[str, list[dict]] = {}
    for v in vehicles:
        by_type.setdefault(v["type"], []).append(v)
    cat_util = {t: sum(u30[v["vehicle_id"]]["rented_days"] for v in vs) / (30 * len(vs)) for t, vs in by_type.items()}
    cat_median = {t: median(v["rental_rate"] for v in vs) for t, vs in by_type.items()}
    trend = {}
    for t in by_type:
        cur = repo.bookings_between(c, today - timedelta(days=30), today + timedelta(days=1), t)
        prev = repo.bookings_between(c, today - timedelta(days=60), today - timedelta(days=30), t)
        trend[t] = (cur + 1) / (prev + 1) - 1

    items = []
    for v in vehicles:
        if vehicle_id and v["vehicle_id"] != vehicle_id:
            continue
        vid, t, rate = v["vehicle_id"], v["type"], v["rental_rate"]
        util30 = u30[vid]["rented_days"] / 30
        sug = compute_suggestion(rate, util30, cat_util[t], trend[t], cat_median[t])
        pct = sug["pct"]
        action = "hold" if abs(pct) < 2 else ("increase" if pct > 0 else "decrease")
        suggested = rate if action == "hold" else float(round(rate * (1 + pct / 100) / 10) * 10)
        pct_actual = round((suggested - rate) / rate * 100, 1)
        it = {"vehicle_id": vid, "vehicle": f"{v['brand']} {v['model']}", "type": t, "plate_number": v["plate_number"],
              "current_rate": rate, "suggested_rate": suggested, "pct_change": pct_actual, "action": action,
              "signals": {"utilisation_30d": round(util30, 3), "utilisation_90d": round(u90[vid]["rented_days"] / 90, 3),
                          "category_utilisation_30d": round(cat_util[t], 3), "bookings_90d": u90[vid]["bookings"],
                          "category_demand_trend_pct": round(trend[t] * 100, 1), "category_median_rate": cat_median[t],
                          "contributions_pct": sug["terms"]},
              "confidence": _confidence(u90[vid]["bookings"], history_days), "requires_admin_approval": True}
        if days:
            long_note = days >= 7
            it["quote"] = {"days": days, "at_current_rate": round(rate * days, 2), "at_suggested_rate": round(suggested * days, 2),
                           "note": "Long rentals (7+ days) may justify a volume discount; decided by the admin." if long_note else None}
        items.append(it)
    items.sort(key=lambda i: -abs(i["pct_change"]))

    mode = "rule_based"
    to_explain = items[:10]
    out = llm_client.try_json(SYSTEM, f"Today {today}. Data: " + str([
        {"vehicle_id": i["vehicle_id"], "vehicle": i["vehicle"], "current_rate": i["current_rate"],
         "suggested_rate": i["suggested_rate"], "pct_change": i["pct_change"], "signals": i["signals"]} for i in to_explain]), _Reasons)
    reasons = {}
    if out:
        for r in out.reasons:
            try:
                reasons[int(r["vehicle_id"])] = str(r["text"])[:300]
            except (KeyError, ValueError, TypeError):
                pass
        mode = "llm" if reasons else "rule_based"
    for i in items:
        i["reasoning"] = reasons.get(i["vehicle_id"]) or _template_reason(i)
    quality = {"history_days": history_days, "vehicles_analysed": len(items),
               "note": ("Limited history: treat suggestions as indicative." if history_days < 90 else
                        "Based on available rental history; suggestions are advisory and never applied automatically.")}
    return {"mode": mode, "method": "Rule-based pricing signals capped at ±20% (not machine learning); LLM only phrases the reasoning",
            "cap_pct": CAP_PCT, "data_quality": quality, "results": items}
