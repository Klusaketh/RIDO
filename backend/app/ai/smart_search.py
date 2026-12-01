"""AI Feature 3: Natural-language smart search.

LLM (or rule-based parser) -> validated structured filters -> real DB search via the repository layer.
The model never sees or returns database rows and never writes SQL.
"""
from datetime import date, timedelta
from typing import Literal
from pydantic import BaseModel, Field, model_validator
from ..repositories import vehicle_repository as vrepo
from ..schemas.models import VehicleType, Transmission
from . import llm_client, nlp_rules
from ..services.availability_service import rental_days

TWO_WHEELERS = {"Bike", "Scooter"}


class SearchFilters(BaseModel):
    type: VehicleType | None = None
    vehicle_class: Literal["car", "two_wheeler"] | None = None
    transmission: Transmission | None = None
    fuel_type: Literal["Petrol", "Diesel", "Electric", "Hybrid"] | None = None
    min_seats: int | None = Field(default=None, ge=1, le=60)
    max_price: float | None = Field(default=None, gt=0, le=1_000_000)
    min_price: float | None = Field(default=None, gt=0, le=1_000_000)
    date_from: date | None = None
    date_to: date | None = None
    days: int | None = Field(default=None, ge=1, le=90)
    text: str | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def consistent(self):
        if self.date_from and self.date_to and self.date_to < self.date_from:
            raise ValueError("date_to before date_from")
        if self.min_price and self.max_price and self.min_price > self.max_price:
            raise ValueError("min_price above max_price")
        return self


SYSTEM = """You convert a vehicle-rental search request into JSON filters. You only extract filters; you never answer with vehicles.
Return a single JSON object with exactly these keys (use null when not mentioned):
type (one of Hatchback, Sedan, SUV, MUV, Bike, Scooter, Luxury), vehicle_class ("car" or "two_wheeler", only when no specific type),
transmission (Manual or Automatic), fuel_type (Petrol, Diesel, Electric, Hybrid), min_seats (integer passengers), max_price (rupees per day),
min_price, date_from (YYYY-MM-DD), date_to (YYYY-MM-DD), days (integer rental length), text (a brand or model name if one is mentioned).
Resolve relative dates ("tomorrow", "this weekend", "next weekend" = the upcoming Saturday to Sunday) using today's date. Never invent values."""


def _known_terms(c) -> list[str]:
    terms = set()
    for v in vrepo.list_vehicles(c):
        terms.add(v["brand"].lower())
        terms.add(v["model"].lower())
    return sorted(terms, key=len, reverse=True)


def parse_query(c, query: str, today: date) -> tuple[SearchFilters, str]:
    prompt = f"Today is {today.isoformat()} ({today.strftime('%A')}).\nRequest: {query}"
    parsed = llm_client.try_json(SYSTEM, prompt, SearchFilters)
    if parsed is not None:
        mode = "llm"
        f = parsed
    else:
        mode = "rule_based"
        raw = nlp_rules.parse(query, today)
        q = query.lower()
        raw["text"] = next((t for t in _known_terms(c) if t in q), None)
        f = SearchFilters(**raw)
    # server-side sanity: never search the past
    if f.date_from and f.date_from < today:
        shift = today - f.date_from
        f.date_from = today
        if f.date_to:
            f.date_to = max(f.date_to, today)
    return f, mode


def run_search(c, f: SearchFilters, today: date) -> dict:
    d_from = f.date_from or today
    d_to = f.date_to or d_from
    assumed = f.date_from is None
    vehicles = vrepo.list_vehicles(c, q=f.text, type=f.type, transmission=f.transmission, fuel_type=f.fuel_type,
                                   min_seats=f.min_seats, max_price=f.max_price, min_price=f.min_price,
                                   d_from=d_from, d_to=d_to)
    if f.vehicle_class == "car":
        vehicles = [v for v in vehicles if v["type"] not in TWO_WHEELERS]
    elif f.vehicle_class == "two_wheeler":
        vehicles = [v for v in vehicles if v["type"] in TWO_WHEELERS]
    days = rental_days(d_from, d_to) if f.date_to and f.date_to != d_from else (f.days or 1)
    for v in vehicles:
        v["available"] = True
        v["estimated_total"] = round(v["rental_rate"] * days, 2)
    vehicles.sort(key=lambda v: v["rental_rate"])
    return {"date_from": d_from, "date_to": d_to, "days": days, "dates_assumed": assumed, "results": vehicles}


def smart_search(c, query: str, today: date | None = None) -> dict:
    today = today or date.today()
    f, mode = parse_query(c, query, today)
    res = run_search(c, f, today)
    notes = []
    if res["dates_assumed"]:
        notes.append(f"No dates mentioned, so availability is checked for today ({today.isoformat()}).")
    if not res["results"]:
        notes.append("No vehicles match all of these filters for the requested dates. Try relaxing the budget or dates.")
    return {"query": query, "mode": mode, "filters": f.model_dump(mode="json"),
            "resolved_dates": {"from": res["date_from"], "to": res["date_to"], "days": res["days"]},
            "count": len(res["results"]), "results": res["results"], "notes": notes}
