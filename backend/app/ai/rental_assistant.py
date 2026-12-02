"""AI Feature 1: Conversational rental assistant.

The LLM may only call a fixed set of backend tools (search, availability, cost estimate, booking draft). Each tool is a
service function with validated arguments; there is no SQL access. A booking is only ever a DRAFT: the user confirms it
through the normal booking API after choosing a customer.
"""
from datetime import date, timedelta
from typing import Literal
from pydantic import BaseModel, Field
from ..repositories import vehicle_repository as vrepo
from ..services import availability_service as avail
from . import llm_client, nlp_rules
from .recommendation import RecommendationIn, recommend
from .smart_search import SearchFilters, run_search


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=1000)


class ChatIn(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=20)
    customer_id: int | None = None


SYSTEM = """You are the booking assistant for a vehicle rental company in India. Prices are in rupees (₹) per day.
Today's date is {today} ({weekday}).
Rules:
- Use ONLY the provided tools to find vehicles, check availability, estimate costs and prepare a booking draft. Never invent vehicles, prices or availability.
- If the customer has not given dates, ask for them (or assume tomorrow only if they say so).
- Recommend at most 3 vehicles, and explain briefly why each fits (seats, budget, type, transmission).
- You cannot confirm a booking. When the customer wants one, call create_booking_draft and tell them to press the Book button to confirm.
- Keep answers short and friendly."""


def _tools(c, today: date, trace: list[dict]):
    def _d(s: str) -> date | None:
        try:
            return date.fromisoformat(s) if s else None
        except ValueError:
            return None

    def search_vehicles(vehicle_type: str = "", min_seats: int = 0, max_price_per_day: float = 0.0, transmission: str = "",
                        fuel_type: str = "", date_from: str = "", date_to: str = "") -> dict:
        """Search rental vehicles that are AVAILABLE for the dates. vehicle_type: Hatchback, Sedan, SUV, MUV, Bike, Scooter or Luxury.
        transmission: Manual or Automatic. Dates are YYYY-MM-DD. Leave arguments empty/0 when not required."""
        try:
            f = SearchFilters(type=vehicle_type or None, min_seats=min_seats or None, max_price=max_price_per_day or None,
                              transmission=transmission or None, fuel_type=fuel_type or None,
                              date_from=_d(date_from), date_to=_d(date_to))
        except Exception:
            res = {"error": "invalid filters; use the documented values and YYYY-MM-DD dates"}
            trace.append({"tool": "search_vehicles", "result": res}); return res
        r = run_search(c, f, today)
        items = [{"vehicle_id": v["vehicle_id"], "name": f"{v['brand']} {v['model']}", "type": v["type"], "seats": v["seating_capacity"],
                  "transmission": v["transmission"], "fuel": v["fuel_type"], "rate_per_day": v["rental_rate"],
                  "estimated_total": v["estimated_total"]} for v in r["results"][:6]]
        res = {"dates": f"{r['date_from']} to {r['date_to']}", "days": r["days"], "count": len(r["results"]), "vehicles": items}
        trace.append({"tool": "search_vehicles", "args": f.model_dump(mode="json", exclude_none=True), "result": res})
        return res

    def check_availability(vehicle_id: int, date_from: str, date_to: str) -> dict:
        """Check whether one vehicle is free for the dates (YYYY-MM-DD), considering existing bookings and maintenance."""
        a, b = _d(date_from), _d(date_to)
        if not a or not b or b < a or not vrepo.get(c, vehicle_id):
            res = {"error": "invalid vehicle_id or dates"}
        else:
            res = avail.check_availability(c, vehicle_id, a, b)
            res = {k: str(v) if isinstance(v, date) else v for k, v in res.items()}
        trace.append({"tool": "check_availability", "result": res}); return res

    def estimate_cost(vehicle_id: int, date_from: str, date_to: str) -> dict:
        """Estimate the rental cost for a vehicle between two dates (YYYY-MM-DD)."""
        a, b = _d(date_from), _d(date_to)
        v = vrepo.get(c, vehicle_id)
        if not a or not b or b < a or not v:
            res = {"error": "invalid vehicle_id or dates"}
        else:
            days = avail.rental_days(a, b)
            res = {"vehicle": f"{v['brand']} {v['model']}", "days": days, "rate_per_day": v["rental_rate"],
                   "total": round(v["rental_rate"] * days, 2)}
        trace.append({"tool": "estimate_cost", "result": res}); return res

    def create_booking_draft(vehicle_id: int, date_from: str, date_to: str) -> dict:
        """Prepare (NOT confirm) a booking draft for the customer to review. Dates are YYYY-MM-DD."""
        a, b = _d(date_from), _d(date_to)
        v = vrepo.get(c, vehicle_id)
        if not a or not b or b < a or a < today or not v:
            res = {"error": "invalid vehicle_id or dates (dates must not be in the past)"}
        else:
            reason = avail.conflict_reason(c, vehicle_id, a, b)
            if reason:
                res = {"error": reason}
            else:
                days = avail.rental_days(a, b)
                res = {"draft": True, "vehicle_id": vehicle_id, "vehicle": f"{v['brand']} {v['model']}", "date_from": str(a),
                       "date_to": str(b), "days": days, "rate_per_day": v["rental_rate"], "estimated_total": round(v["rental_rate"] * days, 2),
                       "status": "Not booked yet: the customer must confirm"}
        trace.append({"tool": "create_booking_draft", "result": res}); return res

    return [search_vehicles, check_availability, estimate_cost, create_booking_draft]


def _fallback(c, messages: list[ChatMessage], today: date, customer_id: int | None) -> dict:
    """Deterministic assistant: parse the conversation, rank vehicles with the transparent score, template the reply."""
    text = " ".join(m.content for m in messages if m.role == "user")
    p = nlp_rules.parse(text, today)
    prefs = {k: p[k] for k in ("max_price", "min_seats", "type", "transmission") if p[k]}
    if not prefs:
        return {"reply": "I can help you find a vehicle. Tell me how many passengers, your budget per day, the vehicle type "
                         "(SUV, sedan, hatchback...), and when you need it.", "vehicles": [], "booking_draft": None}
    days = p["days"] or 1
    start = p["date_from"] or (today + timedelta(days=1))
    assumed = p["date_from"] is None
    req = RecommendationIn(budget_per_day=p["max_price"], passengers=p["min_seats"], days=days, type=p["type"],
                           transmission=p["transmission"], date_from=start, customer_id=customer_id, limit=3)
    rec = recommend(c, req, today)
    if not rec["results"]:
        return {"reply": "I couldn't find an available vehicle matching those requirements for those dates. "
                         "Try a different budget, vehicle type or dates.", "vehicles": [], "booking_draft": None}
    top = rec["results"]
    lines = [f"Here are the best matches for {days} day(s) starting {rec['date_from']}"
             + (" (I assumed tomorrow since no date was given)" if assumed else "") + ":"]
    for i, r in enumerate(top, 1):
        v = r["vehicle"]
        lines.append(f"{i}. {v['brand']} {v['model']} ({v['type']}, {v['seating_capacity']} seats, {v['transmission']}): "
                     f"₹{v['rental_rate']:,.0f}/day, about ₹{r['estimated_total']:,.0f} total. Match {r['match_score']:.0f}/100.")
    if rec.get("note"):
        lines.append(rec["note"])
    best = top[0]
    lines.append(f"My top pick is the {best['vehicle']['brand']} {best['vehicle']['model']}. Press Book to continue.")
    draft = {"draft": True, "vehicle_id": best["vehicle"]["vehicle_id"], "vehicle": f"{best['vehicle']['brand']} {best['vehicle']['model']}",
             "date_from": str(rec["date_from"]), "date_to": str(rec["date_to"]), "days": days,
             "rate_per_day": best["vehicle"]["rental_rate"], "estimated_total": best["estimated_total"],
             "status": "Not booked yet: the customer must confirm"}
    vehicles = [{"vehicle_id": r["vehicle"]["vehicle_id"], "name": f"{r['vehicle']['brand']} {r['vehicle']['model']}",
                 "type": r["vehicle"]["type"], "seats": r["vehicle"]["seating_capacity"], "transmission": r["vehicle"]["transmission"],
                 "rate_per_day": r["vehicle"]["rental_rate"], "estimated_total": r["estimated_total"], "match_score": r["match_score"]}
                for r in top]
    return {"reply": "\n".join(lines), "vehicles": vehicles, "booking_draft": draft}


def chat(c, body: ChatIn, today: date | None = None) -> dict:
    today = today or date.today()
    if body.messages[-1].role != "user":
        from ..core.errors import AppError
        raise AppError("The last message must come from the user", 422, "validation_error")
    trace: list[dict] = []
    tools = _tools(c, today, trace)
    system = SYSTEM.format(today=today.isoformat(), weekday=today.strftime("%A"))
    reply = llm_client.try_chat(system, [m.model_dump() for m in body.messages], tools)
    if reply:
        vehicles = next((t["result"]["vehicles"] for t in reversed(trace)
                         if t["tool"] == "search_vehicles" and t["result"].get("vehicles")), [])
        draft = next((t["result"] for t in reversed(trace) if t["tool"] == "create_booking_draft" and t["result"].get("draft")), None)
        return {"mode": "llm", "reply": reply[:2000], "vehicles": vehicles, "booking_draft": draft,
                "tool_calls": [{"tool": t["tool"], "args": t.get("args")} for t in trace]}
    out = _fallback(c, body.messages, today, body.customer_id)
    return {"mode": "rule_based", **out, "tool_calls": [],
            "notice": "AI provider offline: using the rule-based assistant."}
