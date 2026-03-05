import hashlib
import base64
from pydantic import model_validator
from pydantic_settings import BaseSettings

# Chave estável para dev — derivada do nome do projeto, consistente entre processos/restarts
_DEV_SECRET_KEY = hashlib.sha256(b"ai-finance-app-dev-only").hexdigest()
_DEV_HOTMART_AES256_KEY = base64.b64encode(
    hashlib.sha256(b"ai-finance-app-hotmart-aes256-dev-only").digest()
).decode()


class Settings(BaseSettings):
    app_name: str = "AI Finance App"
    debug: bool = False
    environment: str = "development"

    # Database
    database_url: str = "sqlite:///./dev.db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    use_fake_redis: bool = False

    # CORS
    frontend_url: str = "http://localhost:3000"
    cookie_domain: str = ""

    # Agent Engine
    agent_engine_url: str = "http://localhost:8080"
    agent_engine_auth_token: str = ""

    # Hotmart webhook
    hotmart_webhook_secret: str = "test-webhook-secret"
    hotmart_signature_header: str = "x-hotmart-signature"
    hotmart_data_encryption_key: str = _DEV_HOTMART_AES256_KEY

    # JWT — em produção DEVE ser definido via env var SECRET_KEY
    secret_key: str = ""
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    auth_rate_limit_attempts: int = 5
    auth_rate_limit_window_seconds: int = 60
    csrf_header_name: str = "x-csrf-token"
    terms_version: str = "2026-03-03.1"
    privacy_policy_version: str = "2026-03-03.1"

    model_config = {"env_file": ".env", "extra": "ignore"}

    @model_validator(mode="after")
    def _validate_production_config(self) -> "Settings":
        if self.environment == "production":
            if not self.secret_key:
                raise ValueError("SECRET_KEY must be set in production")
            if self.database_url.startswith("sqlite"):
                raise ValueError("SQLite not allowed in production")
            if self.hotmart_webhook_secret == "test-webhook-secret":
                raise ValueError("HOTMART_WEBHOOK_SECRET must be changed in production")
            if self.hotmart_data_encryption_key == _DEV_HOTMART_AES256_KEY:
                raise ValueError("HOTMART_DATA_ENCRYPTION_KEY must be set in production")
            if not self.cookie_domain:
                raise ValueError("COOKIE_DOMAIN must be set in production")
        elif not self.secret_key:
            self.secret_key = _DEV_SECRET_KEY
        return self


settings = Settings()
