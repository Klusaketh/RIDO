"""AI Feature 1 — Conversational Rental Assistant (Gemini function calling).

The model can ONLY call these whitelisted tools, each a thin wrapper over a service:
  search_vehicles · check_availability · estimate_cost · create_booking_draft
Tool arguments are validated with Pydantic before running. Drafts are never saved:
the user confirms in the UI, which calls the normal POST /api/rentals.
"""
import logging
from datetime import date, timedelta

from pydantic import ValidationError

from app.ai import smart_search
from app.ai.llm_client import LLMUnavailable, get_llm
from app.ai.recommendation import recommend
from app.core.config import today
from app.core.errors import AppError
from app.schemas.ai import ChatRequest, RecommendationRequest, SearchFilters, ToolDraftArgs, ToolVehicleArgs
from app.services import availability_service, fleet_service, rental_service

log = logging.getLogger("rental.ai")
MAX_ROUNDS = 5

DATE = {"type": "string", "description": "YYYY-MM-DD"}
DAYS = {"type": "integer", "description": "Rental length in days. Use this whenever the user says how long ('for 3 days'); "
                                          "the server works out the return date."}
END = {"type": "string", "description": "YYYY-MM-DD. Only when the user names a return date or a weekend; otherwise use days."}
TOOLS = [
    {"name": "search_vehicles",
     "description": "Find vehicles that are free for the whole period and match the filters. Returns up to 8, cheapest first.",
     "parameters": {"type": "object", "properties": {
         "vehicle_types": {"type": "array", "items": {"type": "string", "enum": ["Hatchback", "Sedan", "SUV", "MUV", "Bike", "Scooter", "Luxury"]}},
         "max_daily_rate": {"type": "number"}, "min_seats": {"type": "integer"},
         "transmission": {"type": "string", "enum": ["Manual", "Automatic"]},
         "fuel_type": {"type": "string", "enum": ["Petrol", "Diesel", "CNG", "Electric", "Hybrid"]},
         "start_date": DATE, "days": DAYS, "end_date": END,
         "sort": {"type": "string", "enum": ["price_asc", "price_desc", "seats_desc", "popularity"]}},
         "required": ["start_date"]}},
    {"name": "check_availability",
     "description": "Check whether one vehicle is free between two dates (inclusive). Lists conflicting bookings/maintenance.",
     "parameters": {"type": "object", "properties": {"vehicle_id": {"type": "integer"}, "start_date": DATE, "days": DAYS, "end_date": END},
                    "required": ["vehicle_id", "start_date"]}},
    {"name": "estimate_cost",
     "description": "Exact rental cost for a vehicle and dates: daily rate x max(1, end-start) days.",
     "parameters": {"type": "object", "properties": {"vehicle_id": {"type": "integer"}, "start_date": DATE, "days": DAYS, "end_date": END},
                    "required": ["vehicle_id", "start_date"]}},
    {"name": "create_booking_draft",
     "description": "Prepare (NOT save) a booking the user can confirm with one click. Call when the user wants to book.",
     "parameters": {"type": "object", "properties": {"vehicle_id": {"type": "integer"}, "start_date": DATE, "days": DAYS, "end_date": END,
                                                       "customer_id": {"type": "integer"}},
                    "required": ["vehicle_id", "start_date"]}},
]


def _vehicle_card(v: dict, est: dict | None = None) -> dict:
    return {"vehicle_id": v["vehicle_id"], "name": f"{v['brand']} {v['model']}", "type": v["type"],
            "plate_number": v["plate_number"], "seats": v["seating_capacity"], "transmission": v["transmission"],
            "fuel_type": v["fuel_type"], "rental_rate": float(v["rental_rate"]), "estimate": est}


# ------------------------------------------------------------------ tools
def tool_search_vehicles(args: dict) -> dict:
    f = SearchFilters(vehicle_types=args.get("vehicle_types") or [], max_daily_rate=args.get("max_daily_rate"),
                      min_seats=args.get("min_seats"), transmission=args.get("transmission"),
                      fuel_type=args.get("fuel_type"), date_phrase="explicit",
                      start_date=args.get("start_date"), end_date=args.get("end_date"),
                      sort=args.get("sort") or "price_asc")
    rows, s, e, _ = smart_search.run_filters(f, limit=8)
    return {"period": {"start": s.isoformat(), "end": e.isoformat()}, "count": len(rows),
            "vehicles": [_vehicle_card(v, v["estimate"]) for v in rows]}


def tool_check_availability(args: dict) -> dict:
    a = ToolVehicleArgs(**args)
    r = availability_service.check(a.vehicle_id, a.start_date, a.end_date)
    return {"vehicle_id": a.vehicle_id, "available": r["available"],
            "conflicts": [{k: (v.isoformat() if isinstance(v, date) else v) for k, v in c.items()} for c in r["conflicts"]]}


def tool_estimate_cost(args: dict) -> dict:
    a = ToolVehicleArgs(**args)
    q = rental_service.quote(a.vehicle_id, a.start_date, a.end_date)
    return {k: q[k] for k in ("daily_rate", "days", "total_amount", "formula", "available")}


def tool_create_booking_draft(args: dict) -> dict:
    a = ToolDraftArgs(**args)
    if a.start_date < today():
        return {"ok": False, "error": "Start date is in the past"}
    v = fleet_service.get_vehicle(a.vehicle_id)
    q = rental_service.quote(a.vehicle_id, a.start_date, a.end_date)
    if not q["available"]:
        return {"ok": False, "error": "Vehicle is not available for those dates"}
    return {"ok": True, "draft": {"vehicle": _vehicle_card(v), "customer_id": a.customer_id,
                                  "rental_date": a.start_date.isoformat(), "return_date": a.end_date.isoformat(),
                                  "calculation": {k: q[k] for k in ("daily_rate", "days", "total_amount", "formula")},
                                  "status": "draft — not saved until confirmed"}}


REGISTRY = {"search_vehicles": tool_search_vehicles, "check_availability": tool_check_availability,
            "estimate_cost": tool_estimate_cost, "create_booking_draft": tool_create_booking_draft}


def _with_end_date(args: dict) -> dict:
    """"3 days from 3 Dec" -> return on 6 Dec = 3 billed days. Calculated here, never by the model."""
    args = dict(args)
    days = args.pop("days", None)
    if days is not None:
        days = int(days)
        if not 1 <= days <= 90:
            raise ValueError("days must be between 1 and 90")
        args["end_date"] = (date.fromisoformat(str(args.get("start_date"))) + timedelta(days=days)).isoformat()
    elif not args.get("end_date"):
        raise ValueError("Give either days or end_date")
    return args


def run_tool(name: str, args: dict, *, portal_customer: int | None = None) -> dict:
    fn = REGISTRY.get(name)
    if fn is None:
        return {"error": f"Unknown tool {name}"}
    if portal_customer is not None and name == "create_booking_draft":
        args = {**args, "customer_id": portal_customer}      # never trust an id from the conversation
    try:
        result = fn(_with_end_date(args))
        if portal_customer is not None:
            result.pop("conflicts", None)                    # other customers' bookings / workshop notes
        return result
    except ValidationError as e:
        return {"error": "Invalid arguments", "details": [x["msg"] for x in e.errors()][:3]}
    except AppError as e:
        return {"error": e.message}
    except (ValueError, TypeError) as e:
        return {"error": f"Invalid arguments: {e}"}


def _system(customer_id: int | None) -> str:
    t = today()
    return (f"You are RIDO's rental desk assistant for an Indian vehicle rental company. Today is {t.isoformat()} "
            f"({t:%A}). Prices are INR per day; cost = daily rate x max(1, end - start) days.\n"
            "Rules: use the tools for every fact about vehicles, availability and prices — never invent vehicles, "
            "IDs or prices. Work out the start date from today's date. When the user says how long, pass days and do "
            "not calculate the return date yourself; quote the dates, days and totals the tools return. If no start date is given assume today. Recommend at most 3 vehicles, "
            "explain briefly why each fits (seats, budget, type, transmission). When the user wants to book, call "
            "create_booking_draft and tell them to press 'Confirm booking' — you cannot save bookings yourself. "
            "Be concise, friendly, use ₹. Write plain text without Markdown (no ** or #); use short lines. Write dates "
            "like 3 Dec and never show vehicle ids to the user. "
            "Ids are only valid within one reply: search again before checking, pricing or drafting a vehicle from earlier." + (f" The selected customer_id is {customer_id}." if customer_id else ""))


def _llm_chat(req: ChatRequest, portal: bool) -> dict:
    llm = get_llm()
    contents = [llm.user_text(m.content) if m.role == "user" else llm.model_text(m.content) for m in req.messages[-12:]]
    calls_log, vehicles, draft = [], {}, None
    for _ in range(MAX_ROUNDS):
        resp = llm.generate_with_tools(system=_system(req.customer_id), contents=contents, tools=TOOLS)
        calls = resp.function_calls or []
        if not calls:
            return {"reply": (resp.text or "").replace("**", "").strip() or "Sorry, I couldn't produce an answer.", "mode": "ai",
                    "tool_calls": calls_log, "vehicles": list(vehicles.values())[:6], "draft": draft}
        contents.append(resp.candidates[0].content)
        parts = []
        for c in calls:
            args = dict(c.args or {})
            if c.name == "create_booking_draft" and req.customer_id and not args.get("customer_id"):
                args["customer_id"] = req.customer_id
            if c.name != "search_vehicles" and args.get("vehicle_id") not in vehicles:
                # Ids aren't in the chat text, so the model may guess one and draft the wrong car. Make it look the car up.
                result = {"error": "Unknown vehicle_id. Call search_vehicles first and use the vehicle_id it returns "
                                   "for the vehicle the user means."}
            else:
                result = run_tool(c.name, args, portal_customer=req.customer_id if portal else None)
            calls_log.append({"name": c.name, "args": args, "ok": "error" not in result})
            for v in result.get("vehicles", []):
                vehicles[v["vehicle_id"]] = v
            if result.get("ok") and result.get("draft"):
                draft = result["draft"]
            parts.append(llm.tool_result(c.name, result))
        contents.append(llm.tool_results_content(parts))
    raise LLMUnavailable("Tool loop did not finish")


def _rule_chat(req: ChatRequest) -> dict:
    """Offline fallback: parse the latest message with the rule parser, rank with the scoring function."""
    text = req.messages[-1].content
    f = smart_search.rule_parse(text)
    t = today()
    start = t
    if f.date_phrase in ("tomorrow", "day_after_tomorrow", "this_weekend", "next_weekend", "next_week"):
        from app.ai.date_resolver import resolve
        start, _, _ = resolve(f.date_phrase, t)
    days = f.duration_days or 1
    rec = recommend(RecommendationRequest(
        budget_per_day=f.max_daily_rate or 100000, passengers=f.min_seats or 1, duration_days=days, start_date=start,
        vehicle_type=f.vehicle_types[0] if len(f.vehicle_types) == 1 else None,
        transmission=f.transmission, customer_id=req.customer_id), top_n=3)
    recs = rec["recommendations"]
    calls = [{"name": "search_vehicles", "args": f.model_dump(mode="json", exclude_none=True), "ok": True}]
    if not recs:
        return {"reply": "I couldn't find a free vehicle matching that. Try a higher budget, fewer seats or other dates.",
                "mode": "rule_based", "tool_calls": calls, "vehicles": [], "draft": None}
    end = start + timedelta(days=days)
    lines = [f"Here are the best matches for {start:%d %b} → {end:%d %b} ({days} day{'s' if days > 1 else ''}):"]
    for i, r in enumerate(recs, 1):
        v = r["vehicle"]
        lines.append(f"{i}. {v['brand']} {v['model']} ({v['type']}, {v['seating_capacity']} seats, {v['transmission']}) — "
                     f"₹{float(v['rental_rate']):,.0f}/day, total ₹{r['estimate']['total_amount']:,.0f} · match {r['match_score']}/100")
    lines.append("I've prepared a booking draft for the top pick — press 'Confirm booking' to save it.")
    draft = tool_create_booking_draft({"vehicle_id": recs[0]["vehicle"]["vehicle_id"], "start_date": start,
                                       "end_date": end, "customer_id": req.customer_id})
    calls.append({"name": "create_booking_draft", "args": {"vehicle_id": recs[0]["vehicle"]["vehicle_id"]}, "ok": draft.get("ok", False)})
    return {"reply": "\n".join(lines), "mode": "rule_based", "tool_calls": calls,
            "vehicles": [_vehicle_card(r["vehicle"], r["estimate"]) for r in recs], "draft": draft.get("draft")}


def chat(req: ChatRequest, *, portal: bool = False) -> dict:
    if get_llm().available:
        try:
            return _llm_chat(req, portal)
        except LLMUnavailable as e:
            log.warning("assistant falling back to rules: %s", e)
    return _rule_chat(req)
