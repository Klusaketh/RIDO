"""The ONE place the backend talks to the LLM provider (Google Gemini).

- The API key lives only in the backend environment (GEMINI_API_KEY).
- Every structured response is validated with Pydantic before use.
- Any failure (no key, timeout, quota, bad JSON) raises LLMUnavailable so each
  AI feature can fall back to its rule-based path and report mode="rule_based".
"""
from __future__ import annotations

import copy
import logging
import time
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.core.config import get_settings

log = logging.getLogger("rental.ai")
T = TypeVar("T", bound=BaseModel)
PAUSE_SECONDS = 30


class LLMUnavailable(Exception):
    pass


def json_schema_for(model: type[BaseModel]) -> dict:
    """Pydantic JSON schema with $refs inlined and noise removed (friendlier to Gemini)."""
    schema = model.model_json_schema()
    defs = schema.pop("$defs", {})

    def walk(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node:
                return walk(copy.deepcopy(defs[node["$ref"].split("/")[-1]]))
            # "title"/"default" are noise as schema keywords, but a FIELD may be called "title" (see Insight).
            return {k: ({name: walk(p) for name, p in v.items()} if k == "properties" else walk(v))
                    for k, v in node.items() if k not in ("title", "default")}
        if isinstance(node, list):
            return [walk(x) for x in node]
        return node

    return walk(schema)


class LLMClient:
    def __init__(self) -> None:
        s = get_settings()
        self.model = s.gemini_model
        self._client = None
        self.last_error: str | None = None
        self.last_success: str | None = None
        self._paused_until = 0.0          # after an outage, use the rules at once instead of waiting again
        if s.ai_enabled:
            from google import genai
            from google.genai import types
            self._types = types
            self._client = genai.Client(
                api_key=s.gemini_api_key,
                http_options=types.HttpOptions(timeout=int(s.ai_timeout_seconds * 1000)),
            )

    @property
    def available(self) -> bool:
        return self._client is not None

    def _config(self, **kwargs):
        types = self._types
        if "2.5" in self.model and "pro" not in self.model:
            kwargs.setdefault("thinking_config", types.ThinkingConfig(thinking_budget=0))  # low latency on stage
        return types.GenerateContentConfig(**kwargs)

    def _call(self, contents, config, attempts: int = 2):
        if not self.available:
            raise LLMUnavailable("GEMINI_API_KEY not configured")
        if time.monotonic() < self._paused_until:
            raise LLMUnavailable("LLM provider paused after a recent failure")
        last: Exception | None = None
        for i in range(attempts):
            started = time.monotonic()
            try:
                resp = self._client.models.generate_content(model=self.model, contents=contents, config=config)
                self.last_success = datetime.now(timezone.utc).isoformat()
                self.last_error = None
                return resp
            except Exception as e:                       # network, quota, 5xx ...
                last = e
                # e.g. "ClientError 401 UNAUTHENTICATED": the provider's reason, never the message text or the key
                self.last_error = " ".join(str(x) for x in (type(e).__name__, getattr(e, "code", None), getattr(e, "status", None)) if x)
                code = getattr(e, "code", None)
                log.warning("LLM call failed (%s %s), attempt %d", type(e).__name__, code, i + 1)
                if isinstance(code, int) and 400 <= code < 500 and code != 429:
                    break                                # our request is wrong: retrying can't help
                if code == 429 or i == attempts - 1 or time.monotonic() - started > 4:
                    self._paused_until = time.monotonic() + PAUSE_SECONDS
                    break                                # quota used up, or too slow to make the user wait twice
                time.sleep(0.6)
        raise LLMUnavailable(f"LLM provider error: {type(last).__name__}")

    def generate_json(self, *, system: str, prompt: str, schema: type[T], temperature: float = 0.2) -> T:
        config = self._config(
            system_instruction=system,
            temperature=temperature,
            response_mime_type="application/json",
            response_json_schema=json_schema_for(schema),
        )
        resp = self._call(prompt, config)
        try:
            return schema.model_validate_json(resp.text or "")
        except ValidationError as e:
            log.warning("LLM returned JSON that failed validation: %d errors", e.error_count())
            raise LLMUnavailable("LLM output failed validation") from None

    def generate_with_tools(self, *, system: str, contents: list, tools: list[dict], temperature: float = 0.2):
        types = self._types
        decls = [types.FunctionDeclaration(name=t["name"], description=t["description"],
                                           parameters_json_schema=t["parameters"]) for t in tools]
        config = self._config(
            system_instruction=system,
            temperature=temperature,
            tools=[types.Tool(function_declarations=decls)],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        return self._call(contents, config)

    # helpers for the assistant's tool loop -----------------------------
    def user_text(self, text: str):
        return self._types.Content(role="user", parts=[self._types.Part.from_text(text=text)])

    def model_text(self, text: str):
        return self._types.Content(role="model", parts=[self._types.Part.from_text(text=text)])

    def tool_result(self, name: str, result: dict):
        return self._types.Part.from_function_response(name=name, response={"result": result})

    def tool_results_content(self, parts: list):
        return self._types.Content(role="user", parts=parts)

    def status(self) -> dict:
        return {"provider": "gemini", "model": self.model, "configured": self.available,
                "last_success": self.last_success, "last_error": self.last_error}


@lru_cache
def get_llm() -> LLMClient:
    return LLMClient()
