from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "AI Finance App"
    debug: bool = False

    # Database
    database_url: str = "sqlite:///./dev.db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    use_fake_redis: bool = True

    # CORS
    frontend_url: str = "http://localhost:3000"

    # Agent Engine
    agent_engine_url: str = "http://localhost:8080"

    # JWT
    secret_key: str = "dev-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
