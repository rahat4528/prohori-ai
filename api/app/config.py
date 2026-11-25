"""
Prohori AI - Environment & Configuration Settings
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "infra/.env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_NAME: str = "Prohori AI - Security Operations Center"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    # Database
    # Default connects to local Postgres or fallback to SQLite for quick tests if desired
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/prohori"

    # Server settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # Alert engine & retention guardrails
    EVENT_RETENTION_MAX: int = 5000
    ALERT_DEDUP_WINDOW_SEC: int = 10
    INGEST_MAX_EVENTS_PER_MIN: int = 1200

    @property
    def async_database_url(self) -> str:
        """Ensure standard async driver prefix for SQLAlchemy."""
        url = self.DATABASE_URL
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgresql://") and not url.startswith("postgresql+asyncpg://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url


settings = Settings()

