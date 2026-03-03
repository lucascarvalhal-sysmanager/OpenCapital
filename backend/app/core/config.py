import hashlib
from pydantic import model_validator
from pydantic_settings import BaseSettings

# Chave estável para dev — derivada do nome do projeto, consistente entre processos/restarts
_DEV_SECRET_KEY = hashlib.sha256(b"ai-finance-app-dev-only").hexdigest()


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

    # Agent Engine
    agent_engine_url: str = "http://localhost:8080"

    # JWT — em produção DEVE ser definido via env var SECRET_KEY
    secret_key: str = ""
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = {"env_file": ".env", "extra": "ignore"}

    @model_validator(mode="after")
    def _validate_production_config(self) -> "Settings":
        if self.environment == "production":
            if not self.secret_key:
                raise ValueError("SECRET_KEY must be set in production")
            if self.database_url.startswith("sqlite"):
                raise ValueError("SQLite not allowed in production")
        elif not self.secret_key:
            self.secret_key = _DEV_SECRET_KEY
        return self


settings = Settings()
