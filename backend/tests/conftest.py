from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
import app.core.redis as redis_module


def _is_safe_test_database_url(database_url: str) -> bool:
    normalized = database_url.strip().lower()
    if normalized.startswith("sqlite"):
        return True

    # Only local Postgres is considered safe for destructive test resets.
    # Cloud SQL (via /cloudsql socket or remote hosts) is always blocked.
    parsed = urlparse(database_url)
    host = (parsed.hostname or "").lower()
    db_name = (parsed.path or "").lstrip("/").lower()
    safe_db_markers = ("test", "pytest", "tmp")
    is_local_postgres = host in {"localhost", "127.0.0.1"}
    return is_local_postgres and any(marker in db_name for marker in safe_db_markers)


@pytest.fixture(scope="session", autouse=True)
def guard_against_destructive_db_tests():
    if not _is_safe_test_database_url(settings.database_url):
        pytest.exit(
            "Unsafe DATABASE_URL for pytest. Tests execute drop_all/create_all and can erase data. "
            "Use SQLite for tests (ex: DATABASE_URL=sqlite:///./test.db) or a dedicated local test DB "
            "(name containing 'test' on localhost/127.0.0.1). "
            "Cloud SQL databases are blocked for destructive test execution.",
            returncode=2,
        )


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
