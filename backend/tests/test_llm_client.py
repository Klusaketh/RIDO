"""LLM plumbing that only matters with a real key: schemas, retries, outage handling and tool dates."""
from types import SimpleNamespace

import pytest

from app.ai import llm_client
from app.ai.llm_client import LLMClient, LLMUnavailable, json_schema_for
from app.ai.rental_assistant import TOOLS, run_tool
from app.ai.smart_search import rule_parse
from app.schemas.ai import BusinessReport, Explanations, PricingNarratives, SearchFilters


class ApiError(Exception):
    def __init__(self, code):
        super().__init__(str(code))
        self.code = code


def _check(node):
    if isinstance(node, dict):
        if "required" in node:
            assert set(node["required"]) <= set(node["properties"]), node
        assert "$ref" not in node
        for v in node.values():
            _check(v)
    elif isinstance(node, list):
        for v in node:
            _check(v)


@pytest.mark.parametrize("model", [BusinessReport, Explanations, PricingNarratives, SearchFilters])
def test_schema_keeps_every_required_field(model):
    _check(json_schema_for(model))


def _client(monkeypatch, error):
    calls = []

    def generate_content(**_):
        calls.append(1)
        raise error
    monkeypatch.setattr(llm_client.time, "sleep", lambda _: None)
    c = LLMClient()
    c._client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    return c, calls


@pytest.mark.parametrize("code, attempts, paused", [(400, 1, False), (429, 1, True), (503, 2, True)])
def test_failures_fall_back_fast(monkeypatch, code, attempts, paused):
    c, calls = _client(monkeypatch, ApiError(code))
    for _ in range(2):
        with pytest.raises(LLMUnavailable):
            c._call("hi", None)
    # a bad request is tried again next time; an outage or used-up quota is not, until the pause ends
    assert len(calls) == (attempts if paused else attempts * 2)


def test_server_calculates_return_date_from_days():
    from datetime import timedelta
    from app.core.config import today
    start = (today() + timedelta(days=200)).isoformat()
    out = run_tool("create_booking_draft", {"vehicle_id": 2, "start_date": start, "days": 3})
    assert out["draft"]["return_date"] == (today() + timedelta(days=203)).isoformat()
    assert out["draft"]["calculation"]["days"] == 3
    for bad in ({}, {"days": 0}, {"days": 500}, {"days": "many"}):
        assert "error" in run_tool("estimate_cost", {"vehicle_id": 2, "start_date": start, **bad})
    assert "error" in run_tool("estimate_cost", {"vehicle_id": 2, "start_date": "soon", "days": 2})
    assert all("days" in t["parameters"]["properties"] for t in TOOLS)


def test_not_more_than_is_a_maximum():
    f = rule_parse("automatic for 5 people, not more than \u20b93500")
    assert f.max_daily_rate == 3500 and f.min_daily_rate is None
    assert rule_parse("more than \u20b95000").min_daily_rate == 5000


def test_money_is_formatted_before_the_llm_sees_it():
    from app.ai.business_insights import for_llm, inr
    assert [inr(x) for x in (0, 999, 1000, 100000, 8008422.0, 12345678)] == \
        ["\u20b90", "\u20b9999", "\u20b91,000", "\u20b91,00,000", "\u20b980,08,422", "\u20b91,23,45,678"]
    assert for_llm({"vehicle_id": 7, "rows": [{"revenue": 688500.0, "rentals": 46}]}) == \
        {"rows": [{"revenue": "\u20b96,88,500", "rentals": 46}]}


def test_assistant_cannot_draft_a_guessed_vehicle(monkeypatch):
    """The model first guesses an id of a car that IS free; the server must refuse until it has searched."""
    from datetime import timedelta
    from app.ai import rental_assistant
    from app.core.config import today
    from app.schemas.ai import ChatMessage, ChatRequest
    start = (today() + timedelta(days=210)).isoformat()

    def call(name, **args):
        return SimpleNamespace(function_calls=[SimpleNamespace(name=name, args={"start_date": start, "days": 2, **args})],
                               candidates=[SimpleNamespace(content="c")], text=None)
    script = [call("create_booking_draft", vehicle_id=3), call("search_vehicles", vehicle_types=["Hatchback"]),
              call("create_booking_draft", vehicle_id=2), SimpleNamespace(function_calls=[], text="Done", candidates=[])]
    results = []
    fake = SimpleNamespace(available=True, user_text=str, model_text=str, tool_results_content=list,
                           generate_with_tools=lambda **_: script.pop(0),
                           tool_result=lambda name, result: results.append((name, result)))
    monkeypatch.setattr(rental_assistant, "get_llm", lambda: fake)
    out = rental_assistant.chat(ChatRequest(messages=[ChatMessage(role="user", content="book the first one")]))
    assert "Unknown vehicle_id" in results[0][1]["error"]
    assert out["mode"] == "ai" and out["draft"]["vehicle"]["vehicle_id"] == 2
    assert [c["ok"] for c in out["tool_calls"]] == [False, True, True]


def test_pasted_settings_are_trimmed_and_errors_name_the_reason(monkeypatch):
    from app.core.config import Settings
    s = Settings(database_url=" postgresql://u:p@h/db\n", jwt_secret="x" * 40, gemini_api_key=' "AQ.abc" \n')
    assert s.gemini_api_key == "AQ.abc" and s.database_url == "postgresql+psycopg://u:p@h/db"
    err = ApiError(401)
    err.status = "UNAUTHENTICATED"
    c, _ = _client(monkeypatch, err)
    with pytest.raises(LLMUnavailable):
        c._call("hi", None)
    assert c.last_error == "ApiError 401 UNAUTHENTICATED"
