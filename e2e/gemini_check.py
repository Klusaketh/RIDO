"""Runs all five AI features against the real Gemini API and says whether each one really used it.

    cd backend && python ../e2e/gemini_check.py        # GEMINI_MODEL=... to try another model
Read-only: it never saves a booking. Uses about 10 Gemini requests.
"""
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

from app.ai import business_insights, pricing, recommendation, rental_assistant, smart_search  # noqa: E402
from app.ai import llm_client  # noqa: E402
from app.core.config import today  # noqa: E402
from app.schemas.ai import ChatMessage, ChatRequest, PricingRequest, RecommendationRequest  # noqa: E402

logging.basicConfig(level=logging.WARNING, format="      log: %(message)s")
llm = llm_client.get_llm()
print(f"model: {llm.model}   today: {today()}")
bad = 0


def run(name, fn, show):
    global bad
    t = time.time()
    out = fn()
    ok = out["mode"] == "ai"
    bad += not ok
    print(f"\n{'OK  ' if ok else 'FELL BACK'} {name}  ({time.time() - t:.1f}s)")
    for line in show(out):
        print("     ", line)


run("smart search", lambda: smart_search.smart_search("something automatic for my family of 5 next weekend, not more than 3.5k a day"),
    lambda o: [o["filters"], o["interpretation"], [f"{v['brand']} {v['model']}" for v in o["results"]][:5]])
run("recommendations", lambda: recommendation.recommend(RecommendationRequest(budget_per_day=3500, passengers=5, duration_days=3)),
    lambda o: [o["summary"], *[f"{r['match_score']} {r['vehicle']['model']}: {r['explanation']}" for r in o["recommendations"][:2]]])
run("pricing", lambda: pricing.suggest(PricingRequest()),
    lambda o: [f"{r['name']} {r['current_price']:.0f}->{r['suggested_price']:.0f}: {r['reasoning']}" for r in o["results"][:2]])
run("business insights", business_insights.generate,
    lambda o: [o["summary"], *[f"- {i['title']}: {i['detail']}" for i in o["insights"][:3]]])

history = [ChatMessage(role="user", content="Hi! Five of us are going to Srisailam for three days from tomorrow. SUV, under 3500 a day?")]


def chat():
    return rental_assistant.chat(ChatRequest(messages=history))


def show_chat(o):
    history.append(ChatMessage(role="assistant", content=o["reply"]))
    return [o["reply"].replace("\n", " / "), [(c["name"], c["args"], c["ok"]) for c in o["tool_calls"]],
            o["draft"] and (o["draft"]["vehicle"]["name"], o["draft"]["rental_date"], o["draft"]["return_date"], o["draft"]["calculation"]["formula"])]


run("assistant: search", chat, show_chat)
history.append(ChatMessage(role="user", content="Great, book the first one please"))
run("assistant: follow-up booking draft", chat, show_chat)
print(f"\n{'all features used Gemini' if not bad else f'{bad} feature(s) fell back to rules'}")
sys.exit(bool(bad))
