from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "postgresql://rental:rental_dev@localhost:5432/rentaldb"
    JWT_SECRET: str = "change-me-in-production"
    JWT_EXPIRE_MINUTES: int = 480
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    CORS_ORIGINS: str = "http://localhost:5173"
    ADMIN_EMAIL: str = "admin@rental.local"
    ADMIN_PASSWORD: str = "Admin@12345"
    AI_TIMEOUT_SECONDS: int = 20
    ENVIRONMENT: str = "development"   # set to "production" on the hosting platform

    def assert_safe_for_production(self) -> None:
        if self.ENVIRONMENT.lower() == "production":
            if self.JWT_SECRET == "change-me-in-production" or len(self.JWT_SECRET) < 32:
                raise RuntimeError("JWT_SECRET must be a random value of at least 32 characters in production")
            if self.ADMIN_PASSWORD == "Admin@12345":
                raise RuntimeError("Change ADMIN_PASSWORD from the demo default in production")

    @property
    def sqlalchemy_url(self) -> str:
        url = self.DATABASE_URL
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        return url

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
