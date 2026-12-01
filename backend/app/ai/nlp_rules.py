"""Deterministic natural-language parsing. Used as the fallback when no LLM is available."""
import re
from datetime import date, timedelta

WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
         "eleven": 11, "twelve": 12}
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
TYPES = [("suv", "SUV"), ("sedan", "Sedan"), ("hatchback", "Hatchback"), ("hatch", "Hatchback"), ("muv", "MUV"), ("minivan", "MUV"),
         ("mpv", "MUV"), ("scooter", "Scooter"), ("scooty", "Scooter"), ("motorcycle", "Bike"), ("bike", "Bike"),
         ("luxury", "Luxury"), ("premium", "Luxury")]
NUM = r"(\d+|" + "|".join(WORDS) + r")"


def _n(tok: str) -> int:
    return int(tok) if tok.isdigit() else WORDS[tok]


def _money(s: str, k: str | None) -> float:
    v = float(s.replace(",", ""))
    return v * 1000 if k else v


def _weekend(today: date, nxt: bool) -> tuple[date, date]:
    wd = today.weekday()  # Mon=0 .. Sun=6
    if wd == 5:
        sat = today if not nxt else today + timedelta(days=7)
    elif wd == 6:
        return (today, today) if not nxt else (today + timedelta(days=6), today + timedelta(days=7))
    else:
        sat = today + timedelta(days=5 - wd)
    return sat, sat + timedelta(days=1)


def _explicit_dates(t: str, today: date) -> list[date]:
    found: list[tuple[int, date]] = []
    for m in re.finditer(r"\b(\d{4})-(\d{2})-(\d{2})\b", t):
        try:
            found.append((m.start(), date(int(m[1]), int(m[2]), int(m[3]))))
        except ValueError:
            pass
    mon = "|".join(MONTHS)
    for m in re.finditer(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({mon})[a-z]*\b(?:\s+(\d{{4}}))?", t):
        found.append((m.start(), _mk(int(m[1]), MONTHS[m[2]], m[3], today)))
    for m in re.finditer(rf"\b({mon})[a-z]*\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s+(\d{{4}}))?", t):
        found.append((m.start(), _mk(int(m[2]), MONTHS[m[1]], m[3], today)))
    return [d for _, d in sorted(found) if d]


def _mk(day: int, month: int, year: str | None, today: date) -> date | None:
    try:
        d = date(int(year) if year else today.year, month, day)
        if not year and d < today:
            d = date(today.year + 1, month, day)
        return d
    except ValueError:
        return None


def parse(text: str, today: date) -> dict:
    """Return a filter dict with keys matching SearchFilters (values None when not mentioned)."""
    t = text.lower().replace("₹", " ₹ ")
    out: dict = dict(type=None, vehicle_class=None, transmission=None, fuel_type=None, min_seats=None, max_price=None,
                     min_price=None, date_from=None, date_to=None, days=None, text=None)
    # price
    m = re.search(r"(?:under|below|less than|within|upto|up to|max(?:imum)?(?: of)?|budget(?: of)?|at most|cheaper than|<)\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(k)?\b", t)
    if m:
        out["max_price"] = _money(m[1], m[2])
    m = re.search(r"(?:over|above|more than|at least|minimum|min\.?|>)\s*(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)\s*(k)?\b", t)
    if m:
        out["min_price"] = _money(m[1], m[2])
    if out["max_price"] is None:
        m = re.search(r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)\s*(k)?\s*(?:/|per|a)\s*day", t)
        if m:
            out["max_price"] = _money(m[1], m[2])
    # seats
    m = re.search(rf"\b{NUM}\s*(?:-\s*)?(?:people|persons?|passengers?|seats?|seater|adults|members|pax|friends|riders)\b", t) \
        or re.search(rf"\bfamily of {NUM}\b", t) or re.search(rf"\bfor {NUM}\b(?!\s*(?:days?|nights?|weeks?|hours?))", t)
    if m:
        try:
            out["min_seats"] = _n(m[1])
        except (KeyError, ValueError):
            pass
    # type / class
    for kw, typ in TYPES:
        if re.search(rf"\b{kw}s?\b", t):
            out["type"] = typ
            break
    if not out["type"]:
        if re.search(r"\b(cars?|four[- ]wheelers?)\b", t):
            out["vehicle_class"] = "car"
        elif re.search(r"\b(two[- ]wheelers?|bikes?)\b", t):
            out["vehicle_class"] = "two_wheeler"
    if re.search(r"\bauto(?:matic)?\b", t):
        out["transmission"] = "Automatic"
    elif re.search(r"\bmanual\b", t):
        out["transmission"] = "Manual"
    for kw, fuel in (("electric", "Electric"), ("ev", "Electric"), ("diesel", "Diesel"), ("petrol", "Petrol"), ("hybrid", "Hybrid")):
        if re.search(rf"\b{kw}\b", t):
            out["fuel_type"] = fuel
            break
    # duration
    m = re.search(rf"\b{NUM}\s*(?:-\s*)?(days?|nights?|weeks?)\b", t)
    if m:
        try:
            n = _n(m[1])
            out["days"] = n * 7 if m[2].startswith("week") else n
        except (KeyError, ValueError):
            pass
    elif re.search(r"\b(a|one) week\b|\bweek-?long\b", t):
        out["days"] = 7
    # dates
    exp = _explicit_dates(t, today)
    if len(exp) >= 2:
        out["date_from"], out["date_to"] = exp[0], exp[1]
    elif len(exp) == 1:
        out["date_from"] = exp[0]
    elif "day after tomorrow" in t:
        out["date_from"] = today + timedelta(days=2)
    elif "tomorrow" in t:
        out["date_from"] = today + timedelta(days=1)
    elif re.search(r"\b(today|tonight|right now)\b", t):
        out["date_from"] = today
    elif "next weekend" in t or "this weekend" in t or re.search(r"\bweekend\b", t):
        # "next weekend" = the upcoming Saturday-Sunday; "this weekend" = same, or today..Sunday when already in it
        out["date_from"], out["date_to"] = _weekend(today, nxt=False)
    elif "next week" in t:
        mon = today + timedelta(days=7 - today.weekday())
        out["date_from"], out["date_to"] = mon, mon + timedelta(days=6)
    else:
        m = re.search(rf"\bnext {NUM} days\b", t)
        if m:
            n = _n(m[1])
            out["date_from"], out["date_to"] = today, today + timedelta(days=n - 1)
    if out["date_from"] and not out["date_to"]:
        out["date_to"] = out["date_from"] + timedelta(days=out["days"] or 0)
    if out["date_from"] and out["date_to"] and not out["days"]:
        out["days"] = max((out["date_to"] - out["date_from"]).days, 1)
    return out
