"""AI Feature 5 — Business Insights Generator.

Real SQL aggregates (repository layer) -> deterministic metrics -> Gemini writes a
structured report (validated by Pydantic). Fallback: threshold rules over the same metrics.
"""
from datetime import datetime, timezone
from decimal import Decimal

from app.ai.llm_client import LLMUnavailable, get_llm
from app.core.config import today
from app.core.database import read_only
from app.repositories import report_repository as reports
from app.schemas.ai import BusinessReport


def _f(x) -> float:
    return float(x) if isinstance(x, (Decimal, int, float)) else 0.0


def inr(x) -> str:
    """Indian grouping, like the dashboard: 8008422.0 -> ₹80,08,422"""
    n = round(_f(x))
    head, tail = str(abs(n))[:-3], str(abs(n))[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ("-" if n < 0 else "") + "₹" + ",".join([*groups, tail])


MONEY = {"revenue", "total_revenue", "revenue_this_month", "last_full_month_revenue", "prev_full_month_revenue",
         "outstanding_amount", "maintenance_spend", "rental_rate", "total_spent", "cost"}


def for_llm(node):
    """Amounts become ready-to-quote strings and internal ids are dropped, so the LLM only has to copy."""
    if isinstance(node, dict):
        return {k: (inr(v) if k in MONEY and v is not None else for_llm(v))
                for k, v in node.items() if not k.endswith("_id")}
    if isinstance(node, list):
        return [for_llm(x) for x in node]
    return node


def _clean(rows: list[dict]) -> list[dict]:
    return [{k: (float(v) if isinstance(v, Decimal) else v.isoformat() if hasattr(v, "isoformat") else v)
             for k, v in r.items()} for r in rows]


def collect() -> dict:
    t = today()
    with read_only() as conn:
        s = reports.summary(conn, t)
        trend = reports.revenue_trend(conn, t, 12)
        util = reports.vehicle_utilisation(conn, t)
        data = {
            "summary": s, "trend": trend, "util": util,
            "most_rented": reports.most_rented(conn, 5),
            "top_customers": reports.top_customers(conn, 5),
            "by_type": reports.rentals_by_type(conn),
            "maint": reports.maintenance_costs(conn, t),
            "service_due": reports.service_due(conn, t, 14),
            "activity": reports.customer_activity(conn, t),
        }
    rev = [_f(m["revenue"]) for m in trend]
    last3, prev3 = sum(rev[-4:-1]), sum(rev[-7:-4])          # last 3 complete months vs the 3 before
    fleet_util = sum(_f(u["days_90"]) for u in util) / (90 * max(1, len(util)))
    under = sorted(util, key=lambda u: _f(u["days_90"]))[:5]
    total_rev = _f(s["total_revenue"])
    rentals_total = int(s["completed_rentals"]) + int(s["cancelled_rentals"]) + int(s["active_rentals"]) + int(s["upcoming_reservations"])
    a = data["activity"]
    metrics = {
        "total_revenue": total_rev,
        "revenue_this_month": _f(s["revenue_this_month"]),
        "last_full_month_revenue": rev[-2] if len(rev) > 1 else 0,
        "prev_full_month_revenue": rev[-3] if len(rev) > 2 else 0,
        "mom_change_pct": round((rev[-2] - rev[-3]) / rev[-3] * 100, 1) if len(rev) > 2 and rev[-3] else None,
        "quarter_change_pct": round((last3 - prev3) / prev3 * 100, 1) if prev3 else None,
        "fleet_utilisation_90d_pct": round(fleet_util * 100, 1),
        "total_vehicles": int(s["total_vehicles"]), "active_rentals": int(s["active_rentals"]),
        "overdue_rentals": int(s["overdue_rentals"]),
        "outstanding_amount": _f(s["outstanding_amount"]),
        "maintenance_spend": _f(s["maintenance_spend"]),
        "maintenance_pct_of_revenue": round(_f(s["maintenance_spend"]) / total_rev * 100, 1) if total_rev else None,
        "cancellation_rate_pct": round(int(s["cancelled_rentals"]) / rentals_total * 100, 1) if rentals_total else 0,
        "late_return_count": int(a["late_returns"]), "damage_reports": int(a["damage_reports"]),
        "repeat_customer_pct": round(int(a["repeat_customers"]) / max(1, int(a["customers_with_rentals"])) * 100, 1),
        "active_customers_90d": int(a["active_customers_90d"]), "new_customers_30d": int(a["new_customers_30d"]),
        "vehicles_due_service_14d": len(data["service_due"]),
    }
    return {
        "metrics": metrics,
        "revenue_trend": _clean(trend),
        "most_rented": _clean(data["most_rented"]),
        "underutilised": [{"vehicle_id": u["vehicle_id"], "name": f"{u['brand']} {u['model']}", "type": u["type"],
                           "plate_number": u["plate_number"], "utilisation_90d_pct": round(_f(u["days_90"]) / 90 * 100, 1),
                           "rental_rate": _f(u["rental_rate"])} for u in under],
        "top_customers": _clean(data["top_customers"]),
        "rentals_by_type": _clean(data["by_type"]),
        "maintenance_by_month": _clean(data["maint"]["by_month"]),
        "maintenance_by_issue": _clean(data["maint"]["by_issue_type"]),
        "service_due": _clean(data["service_due"]),
    }


def rule_report(d: dict) -> BusinessReport:
    m = d["metrics"]
    ins, rec = [], []
    q = m["quarter_change_pct"]
    if q is not None:
        ins.append({"title": f"Revenue {'up' if q >= 0 else 'down'} {abs(q):.1f}% quarter-on-quarter",
                    "detail": f"Last three full months vs the three before. Total collected so far: {inr(m['total_revenue'])}.",
                    "category": "revenue", "severity": "positive" if q >= 0 else "warning"})
    if d["most_rented"]:
        top = d["most_rented"][0]
        ins.append({"title": f"{top['brand']} {top['model']} is the most rented vehicle",
                    "detail": f"{int(top['rentals'])} rentals generating {inr(top['revenue'])}.",
                    "category": "fleet", "severity": "positive"})
    idle = [u for u in d["underutilised"] if u["utilisation_90d_pct"] < 20]
    if idle:
        names = ", ".join(u["name"] for u in idle[:3])
        ins.append({"title": f"{len(idle)} vehicle(s) booked less than 20% of the last 90 days",
                    "detail": f"Least used: {names}.", "category": "fleet", "severity": "warning"})
        rec.append({"action": f"Run a discount or reposition {idle[0]['name']}",
                    "rationale": "Idle vehicles still cost insurance and maintenance; see Dynamic Pricing for suggested rates.",
                    "priority": "medium"})
    ins.append({"title": f"Fleet utilisation is {m['fleet_utilisation_90d_pct']:.0f}% (90 days)",
                "detail": f"{m['active_rentals']} rentals are ongoing right now across {m['total_vehicles']} vehicles.",
                "category": "operations", "severity": "neutral"})
    if m["outstanding_amount"] > 0:
        ins.append({"title": f"{inr(m['outstanding_amount'])} outstanding",
                    "detail": "Completed or ongoing rentals with unpaid balances.", "category": "revenue", "severity": "warning"})
        rec.append({"action": "Follow up on unpaid balances", "rationale": f"{inr(m['outstanding_amount'])} is still due.",
                    "priority": "high"})
    if m["maintenance_pct_of_revenue"] is not None:
        ins.append({"title": f"Maintenance is {m['maintenance_pct_of_revenue']:.1f}% of revenue",
                    "detail": f"{inr(m['maintenance_spend'])} spent on services and repairs; {m['damage_reports']} damage reports.",
                    "category": "maintenance", "severity": "warning" if m["maintenance_pct_of_revenue"] > 15 else "neutral"})
    if m["vehicles_due_service_14d"]:
        rec.append({"action": f"Schedule service for {m['vehicles_due_service_14d']} vehicle(s) due within 14 days",
                    "rationale": "Servicing between bookings avoids cancellations.", "priority": "high"})
    ins.append({"title": f"{m['repeat_customer_pct']:.0f}% of customers are repeat renters",
                "detail": f"{m['active_customers_90d']} customers rented in the last 90 days.",
                "category": "customers", "severity": "positive" if m["repeat_customer_pct"] >= 40 else "neutral"})
    if m["overdue_rentals"]:
        rec.append({"action": f"Contact {m['overdue_rentals']} customer(s) with overdue returns",
                    "rationale": "Overdue vehicles block upcoming bookings.", "priority": "high"})
    rec.append({"action": "Offer a loyalty discount to the top 5 customers",
                "rationale": "Repeat customers drive a large share of revenue.", "priority": "low"})
    summary = (f"Total collected revenue is {inr(m['total_revenue'])} with {m['fleet_utilisation_90d_pct']:.0f}% "
               f"fleet utilisation over 90 days.")
    return BusinessReport(summary=summary, insights=ins[:10], recommendations=rec[:8])


def generate() -> dict:
    d = collect()
    mode = "rule_based"
    report = None
    llm = get_llm()
    if llm.available:
        try:
            payload = {k: d[k] for k in ("metrics", "revenue_trend", "most_rented", "underutilised", "top_customers",
                                         "rentals_by_type", "maintenance_by_issue", "service_due")}
            payload["top_customers"] = [{"name": c["name"], "rentals": c["rentals"], "total_spent": c["total_spent"]}
                                        for c in payload["top_customers"]]
            report = llm.generate_json(
                system="You are a business analyst for an Indian vehicle rental company (currency INR). Using ONLY the "
                       "JSON data provided, write: a 3-4 sentence executive summary; 5-8 specific insights covering "
                       "revenue trend, rental performance, popular and underutilised vehicles, customer activity and "
                       "maintenance spending; and 4-6 concrete, prioritised recommendations. Quote real numbers and copy "
                       "money amounts exactly as given (e.g. ₹80,08,422). "
                       "Never mention JSON field names. Do not invent data, forecasts or percentages that are not derivable from the input.",
                prompt=str(for_llm(payload)), schema=BusinessReport, temperature=0.3)
            mode = "ai"
        except LLMUnavailable:
            report = None
    if report is None:
        report = rule_report(d)
    return {"mode": mode, "generated_at": datetime.now(timezone.utc).isoformat(), **report.model_dump(), **d,
            "disclaimer": "Metrics are computed with SQL from live data. The narrative is "
                          + ("written by Gemini from those metrics." if mode == "ai" else "produced by threshold rules (AI provider offline).")
                          + " No machine-learning model is used."}
