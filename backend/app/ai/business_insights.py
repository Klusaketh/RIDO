"""AI Feature 5: AI business insights.

1. SQL aggregates are computed by the repository layer (real data).
2. Deterministic rules produce a baseline report (always available).
3. If an LLM is available it writes the narrative from those aggregates; its JSON output is schema-validated.
Also includes (clearly labelled, non-ML) maintenance risk indicators and a simple demand outlook.
"""
import json
from datetime import date, timedelta
from typing import Literal
from pydantic import BaseModel, Field
from ..repositories import report_repository as repo
from . import llm_client


class Insight(BaseModel):
    title: str = Field(max_length=100)
    detail: str = Field(max_length=500)
    type: Literal["positive", "warning", "info"] = "info"


class BusinessReport(BaseModel):
    summary: str = Field(max_length=700)
    insights: list[Insight] = Field(max_length=10)
    recommendations: list[str] = Field(max_length=8)


def _inr(x: float) -> str:
    return f"₹{x:,.0f}"


def maintenance_risk(rows: list[dict], today: date) -> list[dict]:
    """Rule-based service-risk INDICATOR. Without mileage or sensor data this is not a mechanical-failure prediction."""
    out = []
    for r in rows:
        due = r["next_service_due"]
        overdue = (today - due).days if due else None
        score, reasons = 0, []
        if due is None:
            score += 3; reasons.append("no service date on record")
        elif overdue > 30:
            score += 3; reasons.append(f"service overdue by {overdue} days")
        elif overdue > 0:
            score += 2; reasons.append(f"service overdue by {overdue} days")
        else:
            score += 1; reasons.append(f"service due in {-overdue} days")
        if r["rentals_since_service"] >= 8:
            score += 1; reasons.append(f"{r['rentals_since_service']} rentals since last service")
        if r["damage_events_180d"] >= 1:
            score += 1; reasons.append(f"{r['damage_events_180d']} damage report(s) in 180 days")
        level = "high" if score >= 4 else ("medium" if score >= 2 else "low")
        inspect = today + timedelta(days={"high": 2, "medium": 7, "low": 14}[level])
        out.append({"vehicle_id": r["vehicle_id"], "vehicle": f"{r['brand']} {r['model']}", "plate_number": r["plate_number"],
                    "last_service_date": r["last_service_date"], "next_service_due": due, "risk_level": level,
                    "reasons": reasons, "suggested_inspection_date": inspect})
    order = {"high": 0, "medium": 1, "low": 2}
    out.sort(key=lambda x: order[x["risk_level"]])
    return out


def outlook(c) -> dict:
    hist = repo.monthly_history(c)
    if len(hist) < 4:
        return {"sufficient_data": False, "months_of_history": len(hist),
                "note": "Not enough completed months of history for an outlook (need at least 4)."}
    last3 = hist[-3:]
    bk = sum(m["bookings"] for m in last3) / 3
    rev = sum(m["revenue"] for m in last3) / 3
    demand = repo.type_demand(c, 90)
    tot = sum(d["bookings"] for d in demand) or 1
    return {"sufficient_data": True, "months_of_history": len(hist),
            "method": "Average of the last 3 completed months (statistical estimate, not a trained forecast model)",
            "expected_bookings_next_month": round(bk), "expected_revenue_next_month": round(rev, 2),
            "demand_by_category": [{"type": d["type"], "share_pct": round(d["bookings"] / tot * 100, 1)} for d in demand],
            "accuracy": "Not measured; no back-testing performed."}


def build_aggregates(c, today: date | None = None) -> dict:
    today = today or date.today()
    summary = repo.summary(c)
    trend = repo.revenue_trend(c, 12)
    full = trend[:-1]  # exclude the current partial month
    mom = None
    if len(full) >= 2 and full[-2]["revenue"] > 0:
        mom = round((full[-1]["revenue"] - full[-2]["revenue"]) / full[-2]["revenue"] * 100, 1)
    util = repo.utilisation(c, 90)
    for u in util:
        u["utilisation_90d"] = round(u["rented_days"] / 90, 3)
    under = sorted([u for u in util if u["utilisation_90d"] < 0.20], key=lambda u: u["utilisation_90d"])[:6]
    by_type: dict[str, list[float]] = {}
    for u in util:
        by_type.setdefault(u["type"], []).append(u["utilisation_90d"])
    type_util = sorted(({"type": t, "avg_utilisation_90d": round(sum(v) / len(v), 3), "vehicles": len(v)} for t, v in by_type.items()),
                       key=lambda x: -x["avg_utilisation_90d"])
    maint = repo.maintenance_costs(c, 12)
    maint_90 = sum(m["cost"] for m in maint[-3:])
    rev_90 = sum(t["revenue"] for t in trend[-3:])
    return {
        "as_of": today, "summary": summary, "revenue_trend": trend, "month_over_month_revenue_pct": mom,
        "most_rented_vehicles": repo.most_rented(c, 5), "top_customers": repo.top_customers(c, 5),
        "underutilised_vehicles": [{"vehicle": f"{u['brand']} {u['model']}", "type": u["type"], "utilisation_90d": u["utilisation_90d"],
                                    "rate": u["rental_rate"]} for u in under],
        "utilisation_by_type": type_util, "maintenance_cost_by_month": maint, "maintenance_cost_last_90d": maint_90,
        "revenue_last_90d": rev_90, "customer_activity": repo.customer_activity(c), "rental_quality": repo.late_and_damage_stats(c),
        "maintenance_risk": maintenance_risk(repo.service_risk(c), today), "outlook": outlook(c),
    }


def rule_based_report(a: dict) -> BusinessReport:
    s, ins, rec = a["summary"], [], []
    full = a["revenue_trend"][:-1]
    if len(full) >= 2:
        last, prev = full[-1], full[-2]
        mom = a["month_over_month_revenue_pct"]
        if mom is not None:
            ins.append(Insight(title="Revenue trend", type="positive" if mom >= 0 else "warning",
                               detail=f"Collected revenue in {last['label']} was {_inr(last['revenue'])}, {'up' if mom >= 0 else 'down'} {abs(mom)}% versus {prev['label']} ({_inr(prev['revenue'])})."))
    if a["most_rented_vehicles"]:
        t = a["most_rented_vehicles"][0]
        ins.append(Insight(title="Most popular vehicle", type="info",
                           detail=f"{t['brand']} {t['model']} leads with {t['rentals']} rentals and {_inr(t['revenue'])} billed."))
    if a["utilisation_by_type"]:
        hi, lo = a["utilisation_by_type"][0], a["utilisation_by_type"][-1]
        ins.append(Insight(title="Demand by category", type="info",
                           detail=f"{hi['type']} has the highest 90-day utilisation ({hi['avg_utilisation_90d']:.0%}); {lo['type']} the lowest ({lo['avg_utilisation_90d']:.0%})."))
        if hi["avg_utilisation_90d"] >= 0.5:
            rec.append(f"Consider adding {hi['type']} capacity or reviewing its rates; utilisation is {hi['avg_utilisation_90d']:.0%}.")
    if a["underutilised_vehicles"]:
        names = ", ".join(u["vehicle"] for u in a["underutilised_vehicles"][:4])
        ins.append(Insight(title="Underutilised vehicles", type="warning",
                           detail=f"{len(a['underutilised_vehicles'])} vehicle(s) were rented under 20% of the last 90 days, e.g. {names}."))
        rec.append("Review the AI Dynamic Pricing suggestions and consider promotions for the underutilised vehicles.")
    if a["revenue_last_90d"]:
        share = a["maintenance_cost_last_90d"] / a["revenue_last_90d"] * 100
        ins.append(Insight(title="Maintenance spending", type="warning" if share > 15 else "info",
                           detail=f"Maintenance cost over the last 90 days was {_inr(a['maintenance_cost_last_90d'])}, about {share:.1f}% of collected revenue."))
    risky = [m for m in a["maintenance_risk"] if m["risk_level"] == "high"]
    if risky:
        ins.append(Insight(title="Service risk indicators", type="warning",
                           detail=f"{len(risky)} vehicle(s) show a high service-risk indicator (overdue service, usage, damage reports). This is a scheduling indicator, not a mechanical diagnosis."))
        rec.append(f"Schedule inspections for: {', '.join(m['vehicle'] for m in risky[:4])}.")
    out = s["outstanding_amount"]
    if out > 0:
        pct = out / max(s["total_revenue"], 1) * 100
        ins.append(Insight(title="Outstanding payments", type="warning" if pct > 5 else "info",
                           detail=f"{_inr(out)} is still unpaid on ongoing and completed rentals ({pct:.1f}% of collected revenue)."))
        if pct > 5:
            rec.append("Follow up on unpaid balances before accepting new bookings from those customers.")
    ca, q = a["customer_activity"], a["rental_quality"]
    ins.append(Insight(title="Customer activity", type="info",
                       detail=f"{ca['active_customers_90d']} of {ca['total_customers']} customers rented in the last 90 days; {ca['repeat_customers']} are repeat customers (3+ rentals)."))
    if q["completed"]:
        late = q["late_returns"] / q["completed"] * 100
        ins.append(Insight(title="Return quality", type="warning" if late > 10 else "info",
                           detail=f"{late:.1f}% of completed rentals were returned late; {q['damage_reports']} damage report(s) and {q['cancellations']} cancellations recorded."))
    o = a["outlook"]
    if o["sufficient_data"]:
        ins.append(Insight(title="Outlook (statistical estimate)", type="info",
                           detail=f"Based on the last 3 months, roughly {o['expected_bookings_next_month']} bookings and {_inr(o['expected_revenue_next_month'])} are expected next month."))
    if not rec:
        rec.append("Performance looks stable; keep monitoring utilisation and service schedules.")
    summary = (f"{s['total_vehicles']} vehicles, {s['active_rentals']} active rentals, total collected revenue {_inr(s['total_revenue'])}. "
               f"{s['available_vehicles']} vehicles are available now.")
    return BusinessReport(summary=summary, insights=ins[:10], recommendations=rec[:8])


SYSTEM = """You are a business analyst for a vehicle rental company. You receive aggregated figures computed from the company's database.
Write a concise management report using ONLY numbers present in the data. Do not invent figures or causes you cannot see.
Describe the maintenance risk list as a scheduling indicator, not a mechanical diagnosis. Describe the outlook as a statistical estimate.
Return JSON: {"summary": str, "insights": [{"title": str, "detail": str, "type": "positive"|"warning"|"info"}], "recommendations": [str]}
with 5-8 insights covering: revenue trends, rental performance, most popular vehicles, underutilised vehicles, customer activity,
maintenance spending, and 3-5 actionable recommendations."""


def generate_report(c, today: date | None = None) -> dict:
    a = build_aggregates(c, today)
    baseline = rule_based_report(a)
    payload = json.dumps(a, default=str)
    report = llm_client.try_json(SYSTEM, payload, BusinessReport)
    mode = "llm" if report else "rule_based"
    return {"mode": mode, "generated_at": date.today(), "report": (report or baseline).model_dump(),
            "aggregates": json.loads(payload),
            "disclaimer": "Metrics are computed from live database records. Maintenance risk and the outlook are rule-based indicators, not machine-learning predictions."}
