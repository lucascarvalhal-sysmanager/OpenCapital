import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
import app.core.redis as redis_module


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def force_fake_redis_for_tests():
    original = settings.use_fake_redis
    settings.use_fake_redis = True
    redis_module._redis_client = None
    try:
        yield
    finally:
        settings.use_fake_redis = original
        redis_module._redis_client = None
