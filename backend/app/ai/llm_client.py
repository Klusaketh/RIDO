"""Backend-only LLM access (Gemini). The API key never leaves the server.

Every AI feature calls this module, and falls back to deterministic logic when the
provider is unavailable (no key, network error, timeout, invalid output).
"""
import json
import logging
import re
from typing import Callable, Protocol, TypeVar
from pydantic import BaseModel, ValidationError
from ..core.config import get_settings

logger = logging.getLogger("rental.ai")
T = TypeVar("T", bound=BaseModel)


class LLMUnavailable(Exception):
    pass


class Provider(Protocol):
    def generate_json(self, system: str, prompt: str, schema: type[T]) -> T: ...
    def chat_with_tools(self, system: str, messages: list[dict], tools: list[Callable]) -> str: ...


class GeminiProvider:
    def __init__(self, api_key: str, model: str, timeout_s: int):
        from google import genai
        from google.genai import types
        self._types = types
        self._model = model
        self._client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=timeout_s * 1000))

    def generate_json(self, system: str, prompt: str, schema: type[T]) -> T:
        t = self._types
        try:
            resp = self._client.models.generate_content(
                model=self._model, contents=prompt,
                config=t.GenerateContentConfig(system_instruction=system, response_mime_type="application/json",
                                               temperature=0.2))
            text = (resp.text or "").strip()
            text = re.sub(r"^```(?:json)?|```$", "", text).strip()
            return schema.model_validate(json.loads(text))
        except (ValidationError, json.JSONDecodeError) as e:
            raise LLMUnavailable(f"invalid model output: {type(e).__name__}")
        except Exception as e:
            raise LLMUnavailable(f"provider error: {type(e).__name__}")

    def chat_with_tools(self, system: str, messages: list[dict], tools: list[Callable]) -> str:
        t = self._types
        contents = [t.Content(role="model" if m["role"] == "assistant" else "user", parts=[t.Part(text=m["content"])])
                    for m in messages]
        try:
            resp = self._client.models.generate_content(
                model=self._model, contents=contents,
                config=t.GenerateContentConfig(system_instruction=system, tools=tools, temperature=0.3))
            return (resp.text or "").strip()
        except Exception as e:
            raise LLMUnavailable(f"provider error: {type(e).__name__}")


_override: Provider | None = None


def set_provider(p: Provider | None) -> None:
    """Inject a provider (used by tests)."""
    global _override
    _override = p


def get_provider() -> Provider | None:
    if _override is not None:
        return _override
    s = get_settings()
    if not s.GEMINI_API_KEY:
        return None
    return GeminiProvider(s.GEMINI_API_KEY, s.GEMINI_MODEL, s.AI_TIMEOUT_SECONDS)


def llm_status() -> dict:
    s = get_settings()
    return {"provider": "gemini", "configured": bool(s.GEMINI_API_KEY) or _override is not None,
            "model": s.GEMINI_MODEL if s.GEMINI_API_KEY else None}


def try_json(system: str, prompt: str, schema: type[T]) -> T | None:
    """Return validated structured output, or None when the LLM is unavailable (caller falls back)."""
    p = get_provider()
    if p is None:
        return None
    try:
        return p.generate_json(system, prompt, schema)
    except LLMUnavailable as e:
        logger.warning("LLM unavailable: %s", e)
        return None


def try_chat(system: str, messages: list[dict], tools: list[Callable]) -> str | None:
    p = get_provider()
    if p is None:
        return None
    try:
        out = p.chat_with_tools(system, messages, tools)
        return out or None
    except LLMUnavailable as e:
        logger.warning("LLM unavailable: %s", e)
        return None
