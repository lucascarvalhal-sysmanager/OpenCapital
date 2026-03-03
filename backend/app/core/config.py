import secrets
from pydantic import model_validator
from pydantic_settings import BaseSettings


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
    def _resolve_secret_key(self) -> "Settings":
        if not self.secret_key:
            if self.environment == "production":
                raise ValueError("SECRET_KEY must be set in production")
            self.secret_key = secrets.token_urlsafe(32)
        return self


settings = Settings()
