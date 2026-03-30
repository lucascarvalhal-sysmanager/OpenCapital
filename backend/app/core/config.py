from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    app_name: str = "ai-finance-app-backend"
    log_level: str = "INFO"
    frontend_url: str = "http://localhost:3000"
    checkout_url: str = "http://localhost:3001"
    firebase_project_id: str | None = None
    firebase_storage_bucket: str | None = None
    firebase_credentials_json: str | None = None
    payment_provider: str = "pagarme"  # "pagarme" (ativo) | "stripe" (codigo morto)
    pagarme_api_key: str | None = None
    pagarme_encryption_key: str | None = None
    stripe_secret_key: str | None = None  # codigo morto — mantido para uso futuro
    stripe_publishable_key: str | None = None  # codigo morto
    stripe_webhook_secret: str | None = None  # codigo morto
    panda_video_api_base_url: str | None = None
    panda_video_api_key: str | None = None
    initial_credentials_email_provider: str = "stub"
    initial_credentials_email_sender: str | None = None
    sendgrid_api_key: str | None = None
    sendgrid_from_email: str | None = None
    sendgrid_welcome_template_id: str | None = None
    sendgrid_reset_template_id: str | None = None
    sendgrid_payment_confirmation_template_id: str | None = None
    sendgrid_login_code_template_id: str | None = None
    sendgrid_device_alert_template_id: str | None = None
    sendgrid_whatsapp_from: str | None = None
    rate_limit_window_seconds: int = 60
    rate_limit_max_requests_ip: int = 3
    rate_limit_max_requests_user: int = 3
    agent_runtime_timeout_seconds: float = 120.0
    agent_runtime_retry_attempts: int = 2
    agent_runtime_backoff_min_seconds: float = 1.0
    agent_runtime_backoff_max_seconds: float = 5.0
    agent_runtime_circuit_breaker_failure_threshold: int = 3
    agent_runtime_circuit_breaker_cooldown_seconds: int = 30
    pluggy_client_id: str | None = None
    pluggy_client_secret: str | None = None
    pluggy_api_base_url: str = "https://api.pluggy.ai"
    pluggy_sync_secret: str | None = None
    bigquery_project_id: str | None = None
    bigquery_dataset: str = "sbx"
    bigquery_candles_table: str = "market_candles_1m"
    signals_sync_secret: str | None = None
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    llm_hydration_enabled: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("frontend_url")
    @classmethod
    def validate_frontend_url(cls, value: str) -> str:
        if not value.startswith("http"):
            raise ValueError("FRONTEND_URL must be a valid URL")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
