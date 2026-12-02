"""Application settings, loaded only from environment variables / backend/.env."""
from functools import lru_cache
from zoneinfo import ZoneInfo
from datetime import date, datetime

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str
    jwt_secret: str
    jwt_expire_minutes: int = 480
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    ai_timeout_seconds: float = 12.0
    cors_origins: str = "http://localhost:5173"
    admin_email: str = "admin@rido.in"
    admin_password: str = ""
    timezone: str = "Asia/Kolkata"
    late_fee_multiplier: float = 1.0          # late fee per extra day = daily rate x multiplier

    @field_validator("database_url", "gemini_api_key", "gemini_model", "admin_password", "cors_origins", mode="before")
    @classmethod
    def _trim(cls, v):
        # Values pasted into a hosting dashboard often pick up spaces, line breaks or quotes.
        return v.strip().strip("\"'").strip() if isinstance(v, str) else v

    @field_validator("database_url")
    @classmethod
    def _normalise_db_url(cls, v: str) -> str:
        # Supabase hands out postgres:// or postgresql:// URLs; SQLAlchemy needs the psycopg3 driver name.
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @field_validator("jwt_secret")
    @classmethod
    def _strong_secret(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @property
    def ai_enabled(self) -> bool:
        return bool(self.gemini_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


def today() -> date:
    """Business 'today' in the rental company's timezone (IST by default)."""
    return datetime.now(ZoneInfo(get_settings().timezone)).date()
