import secrets
from pydantic_settings import BaseSettings


def _generate_dev_secret() -> str:
    return secrets.token_urlsafe(32)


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

    @property
    def effective_secret_key(self) -> str:
        if self.secret_key:
            return self.secret_key
        if self.environment == "production":
            raise ValueError("SECRET_KEY must be set in production")
        return _generate_dev_secret()
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
