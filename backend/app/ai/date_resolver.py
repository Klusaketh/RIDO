"""Turns relative date phrases into concrete dates ON THE SERVER, using the business 'today'.

The LLM only labels the phrase (e.g. "next_weekend"); it never computes calendar dates
for relative expressions, so 'tomorrow' always means the server's tomorrow.
"""
from datetime import date, timedelta
from typing import Literal

DatePhrase = Literal["none", "today", "tomorrow", "day_after_tomorrow", "this_weekend",
                     "next_weekend", "next_week", "explicit"]


def upcoming_weekend(t: date) -> tuple[date, date]:
    wd = t.weekday()                    # Mon=0 ... Sat=5, Sun=6
    if wd == 6:
        return t, t
    sat = t + timedelta(days=5 - wd)
    return sat, sat + timedelta(days=1)


def resolve(phrase: str | None, t: date, *, start: date | None = None, end: date | None = None,
            duration_days: int | None = None) -> tuple[date, date, str]:
    """Return (start, end, human description). Explicit dates win over phrases."""
    phrase = phrase or "none"
    if phrase == "explicit" and start:
        s = start
        e = end or (s + timedelta(days=duration_days) if duration_days else s)
        return s, max(e, s), f"{s.isoformat()} to {max(e, s).isoformat()}"
    if phrase == "today":
        s, e, label = t, t, "today"
    elif phrase == "tomorrow":
        s, e, label = t + timedelta(days=1), t + timedelta(days=1), "tomorrow"
    elif phrase == "day_after_tomorrow":
        s = e = t + timedelta(days=2)
        label = "day after tomorrow"
    elif phrase in ("this_weekend", "next_weekend"):
        s, e = upcoming_weekend(t)
        label = "the upcoming weekend"
    elif phrase == "next_week":
        s = t + timedelta(days=7 - t.weekday())
        e = s + timedelta(days=6)
        label = "next week (Mon–Sun)"
    elif start:
        s, e, label = start, end or start, "requested dates"
    else:
        s, e, label = t, t, "today"
    if duration_days and duration_days > 0 and phrase not in ("this_weekend", "next_weekend", "next_week"):
        e = s + timedelta(days=duration_days)
        label += f", {duration_days} day{'s' if duration_days != 1 else ''}"
    return s, e, f"{label} ({s.isoformat()} → {e.isoformat()})"
