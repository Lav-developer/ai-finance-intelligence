"""
Application Configuration

Loads environment variables with sensible defaults for development.
Production deployments must set DATABASE_URL, JWT_SECRET, etc.
"""
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    PROJECT_NAME: str = "AI Financial Intelligence Platform"
    API_V1_PREFIX: str = "/api/v1"
    VERSION: str = "0.1.0"

    # ---- Database --------------------------------------------------------
    # Default to SQLite for environments without Postgres. In production set
    # DATABASE_URL=postgresql://user:pass@host/dbname (driver: psycopg / psycopg2).
    DATABASE_URL: str = "sqlite:///./app.db"

    # ---- Security ---------------------------------------------------------
    JWT_SECRET: str = "change-me-in-production-this-is-a-dev-only-fallback"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    BCRYPT_ROUNDS: int = 12

    # ---- CORS -------------------------------------------------------------
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    ALLOWED_HOSTS: str = "*"

    # ---- AI Provider ------------------------------------------------------
    # Provider-agnostic config. The application does NOT depend on a single
    # vendor - the AI layer uses an LLMProvider abstraction. By default no
    # provider is configured; the platform works without the LLM (only
    # natural-language explanations are disabled).
    LLM_PROVIDER: str = "none"  # none | openai | anthropic | local | mock
    LLM_API_KEY: str = ""
    LLM_MODEL: str = ""

    # ---- Rate limiting ----------------------------------------------------
    RATE_LIMIT_PER_MIN: int = 120

    # ---- Demo data --------------------------------------------------------
    DEMO_USER_EMAIL: str = "demo@afi.local"
    DEMO_USER_PASSWORD: str = "Demo1234!"

    # ---- App environment --------------------------------------------------
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    SEED_DEMO_DATA: bool = False

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
