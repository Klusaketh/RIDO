"""AI Feature 3 — Natural-language Smart Search.

sentence --(Gemini, JSON schema)--> SearchFilters --(Pydantic)--> repository search.
Fallback: deterministic regex parser. The LLM never sees or writes SQL.
"""
import re
from datetime import date

from app.ai.date_resolver import resolve
from app.ai.llm_client import LLMUnavailable, get_llm
from app.core.config import today
from app.schemas.ai import SearchFilters
from app.services import availability_service, billing_service

CAR_TYPES = ["Hatchback", "Sedan", "SUV", "MUV", "Luxury"]
TYPE_WORDS = {
    r"\bsuvs?\b": "SUV", r"\bsedans?\b": "Sedan", r"\bhatch(back)?s?\b": "Hatchback",
    r"\b(muv|mpv|7[- ]?seaters?|minivan|van)s?\b": "MUV", r"\b(bikes?|motorcycles?|motorbikes?)\b": "Bike",
    r"\b(scooters?|scooty|scootys)\b": "Scooter", r"\b(luxury|premium)\b": "Luxury",
}
BRANDS = ["Maruti", "Hyundai", "Tata", "Mahindra", "Honda", "Toyota", "Kia", "MG", "Skoda", "Volkswagen",
          "Royal Enfield", "Bajaj", "TVS", "BMW", "Mercedes", "Audi", "Ather", "Renault", "Nissan"]
NUM_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
             "nine": 9, "ten": 10, "a": 1, "couple": 2}

SYSTEM = """You convert a vehicle-rental search sentence into a JSON filter object for an Indian rental company.
Prices are INR per day. Use only the fields in the schema. Leave fields null/empty when the sentence does not say.
vehicle_types: pick from Hatchback, Sedan, SUV, MUV, Bike, Scooter, Luxury. The word "car" means
[Hatchback, Sedan, SUV, MUV, Luxury] only if no specific type is given. "7 seater"/"family van" -> MUV.
min_seats: number of passengers/people/seats requested.
date_phrase: today | tomorrow | day_after_tomorrow | this_weekend | next_weekend | next_week |
explicit (only when actual calendar dates are given; then fill start_date/end_date as YYYY-MM-DD) | none.
duration_days: "for 3 days" -> 3. Never invent dates for relative phrases; the server resolves them.
sort: price_asc (default / "cheapest"), price_desc ("premium", "best"), seats_desc ("biggest"), popularity ("popular")."""


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def rule_parse(q: str) -> SearchFilters:
    text = q.lower()
    f: dict = {}
    types = [t for pat, t in TYPE_WORDS.items() if re.search(pat, text)]
    if not types and re.search(r"\bcars?\b", text):
        types = CAR_TYPES
    f["vehicle_types"] = list(dict.fromkeys(types))
    m = re.search(r"(?:under|below|less than|(?:not|no) more than|up ?to|within|max(?:imum)?|budget(?: of)?|<=?)\s*(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d+)?)\s*(k)?", text)
    if m:
        f["max_daily_rate"] = _num(m.group(1)) * (1000 if m.group(2) else 1)
    m = re.search(r"(?:above|over|(?<!not )(?<!no )more than|at least|min(?:imum)?)\s*(?:rs\.?|inr|₹)\s*([\d,]+)", text)
    if m:
        f["min_daily_rate"] = _num(m.group(1))
    m = re.search(r"(\d+|" + "|".join(NUM_WORDS) + r")\s*(?:people|persons|passengers|pax|adults|members|seats?|seater|of us)", text)
    if m:
        n = m.group(1)
        f["min_seats"] = int(n) if n.isdigit() else NUM_WORDS[n]
    elif re.search(r"\bfamily\b", text):
        f["min_seats"] = 5
    if re.search(r"\b(automatic|auto)\b", text):
        f["transmission"] = "Automatic"
    elif re.search(r"\b(manual|stick|mt)\b", text):
        f["transmission"] = "Manual"
    for pat, fuel in ((r"\b(electric|ev)\b", "Electric"), (r"\bdiesel\b", "Diesel"), (r"\bcng\b", "CNG"),
                      (r"\bhybrid\b", "Hybrid"), (r"\bpetrol\b", "Petrol")):
        if re.search(pat, text):
            f["fuel_type"] = fuel
            break
    for b in BRANDS:
        if re.search(r"\b" + re.escape(b.lower()) + r"\b", text):
            f["brand"] = b
            break
    for pat, ph in ((r"day after tomorrow", "day_after_tomorrow"), (r"\btomorrow\b", "tomorrow"),
                    (r"\btoday\b|\bright now\b|\bnow\b", "today"), (r"next weekend", "next_weekend"),
                    (r"this weekend|\bweekend\b", "this_weekend"), (r"next week\b", "next_week")):
        if re.search(pat, text):
            f["date_phrase"] = ph
            break
    m = re.search(r"(\d+|" + "|".join(NUM_WORDS) + r")\s*(?:days?|nights?)", text)
    if m:
        n = m.group(1)
        f["duration_days"] = int(n) if n.isdigit() else NUM_WORDS[n]
    elif re.search(r"\ba week\b|\bone week\b", text) and "next week" not in text:
        f["duration_days"] = 7
    if re.search(r"cheap|budget|lowest|affordable", text):
        f["sort"] = "price_asc"
    elif re.search(r"premium|expensive|best", text):
        f["sort"] = "price_desc"
    elif re.search(r"popular", text):
        f["sort"] = "popularity"
    elif re.search(r"biggest|largest|spacious", text):
        f["sort"] = "seats_desc"
    return SearchFilters(**f)


def parse(query: str) -> tuple[SearchFilters, str]:
    llm = get_llm()
    if llm.available:
        try:
            filters = llm.generate_json(system=SYSTEM, prompt=f"Today is {today().isoformat()} ({today():%A}).\n"
                                        f"Sentence: {query}", schema=SearchFilters, temperature=0)
            return filters, "ai"
        except LLMUnavailable:
            pass
    return rule_parse(query), "rule_based"


def run_filters(filters: SearchFilters, limit: int = 50) -> tuple[list[dict], date, date, str]:
    t = today()
    start, end, label = resolve(filters.date_phrase, t, start=filters.start_date, end=filters.end_date,
                                duration_days=filters.duration_days)
    if start < t:
        start, end, label = t, max(end, t), f"today onwards ({t.isoformat()} → {max(end, t).isoformat()})"
    rows = availability_service.search(
        start=start, end=end, types=filters.vehicle_types or None, max_rate=filters.max_daily_rate,
        min_rate=filters.min_daily_rate, min_seats=filters.min_seats, transmission=filters.transmission,
        fuel_type=filters.fuel_type, brand=filters.brand, limit=200)
    key = {"price_asc": lambda v: float(v["rental_rate"]), "price_desc": lambda v: -float(v["rental_rate"]),
           "seats_desc": lambda v: -v["seating_capacity"], "popularity": lambda v: -int(v["total_rentals"] or 0)}
    rows.sort(key=key[filters.sort])
    for v in rows:
        v["estimate"] = billing_service.quote(v["rental_rate"], start, end)
    return rows[:limit], start, end, label


def describe(f: SearchFilters) -> str:
    parts = []
    if f.vehicle_types:
        parts.append("/".join(f.vehicle_types) if len(f.vehicle_types) < 5 else "cars")
    if f.min_seats:
        parts.append(f"{f.min_seats}+ seats")
    if f.transmission:
        parts.append(f.transmission.lower())
    if f.fuel_type:
        parts.append(f.fuel_type.lower())
    if f.brand:
        parts.append(f.brand)
    if f.max_daily_rate:
        parts.append(f"≤ ₹{f.max_daily_rate:,.0f}/day")
    if f.min_daily_rate:
        parts.append(f"≥ ₹{f.min_daily_rate:,.0f}/day")
    return ", ".join(parts) or "all vehicles"


def smart_search(query: str) -> dict:
    filters, mode = parse(query)
    rows, start, end, label = run_filters(filters)
    return {
        "query": query, "mode": mode, "filters": filters.model_dump(mode="json"),
        "period": {"start": start, "end": end, "label": label},
        "interpretation": f"Showing {describe(filters)} free for {label}",
        "count": len(rows), "results": rows,
    }
