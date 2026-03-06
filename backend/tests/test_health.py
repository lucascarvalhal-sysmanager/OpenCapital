from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_success_wrapper() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200

    payload = response.json()
    assert "data" in payload
    assert "meta" in payload
    assert payload["data"]["status"] == "ok"
    assert "timestamp" in payload["meta"]
    assert "request_id" in payload["meta"]


def test_error_contract_returns_error_meta_wrapper() -> None:
    response = client.get("/api/v1/error-test")
    assert response.status_code == 400

    payload = response.json()
    assert "error" in payload
    assert "meta" in payload
    assert payload["error"]["code"] == "TEST_ERROR"
    assert payload["error"]["detail"] == "Controlled error"
    assert "timestamp" in payload["meta"]
    assert "request_id" in payload["meta"]
