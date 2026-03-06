from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_security_headers_are_set() -> None:
    response = client.get("/api/v1/health")
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"
