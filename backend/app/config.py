"""Application configuration, loaded once from the environment."""

from enum import StrEnum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.enums import ResponseFormat


class Environment(StrEnum):
    LOCAL = "local"
    TEST = "test"
    PRODUCTION = "production"


class LogLevel(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Stock Intelligence"
    api_prefix: str = "/api"
    environment: Environment = Environment.LOCAL
    log_level: LogLevel = LogLevel.INFO

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/stock_intelligence"
    database_echo: bool = False

    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"
    openai_timeout_seconds: float = 60.0
    openai_max_output_tokens: int = 1024
    openai_response_format: ResponseFormat = ResponseFormat.JSON_SCHEMA
    # Some newer models only accept their default temperature; leave unset to omit it.
    openai_temperature: float | None = 0.0

    x_bearer_token: str | None = None
    mock_x_api: bool = False
    x_api_base_url: str = "https://api.x.com/2"
    x_posts_max_results: int = 20
    x_api_timeout_seconds: float = 30.0

    cors_origins: str = "http://localhost:5173"

    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7

    telegram_bot_token: str | None = None
    finnhub_api_key: str | None = None
    polygon_api_key: str | None = None
    sec_user_agent: str = "StockIntelligence/0.2 (contact@example.com)"

    digest_cron_hour: int = 6
    digest_cron_minute: int = 30
    digest_timezone: str = "America/New_York"

    anomaly_poll_interval_seconds: int = 300
    anomaly_enabled: bool = True
    anomaly_cooldown_minutes: int = 30

    history_retention_days: int = 90
    max_signal_hours: int = 2160

    worker_enabled: bool = True

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
