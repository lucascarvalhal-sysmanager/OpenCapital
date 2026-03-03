def test_health_endpoint_returns_200(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200


def test_health_response_has_data_field(client):
    response = client.get("/api/v1/health")
    body = response.json()
    assert "data" in body
    assert "meta" in body
    assert body["error"] is None


def test_health_data_contains_status_fields(client):
    response = client.get("/api/v1/health")
    data = response.json()["data"]
    assert "status" in data
    assert "db" in data
    assert "redis" in data
    assert "agent_engine" in data


def test_health_meta_contains_request_id(client):
    response = client.get("/api/v1/health")
    meta = response.json()["meta"]
    assert "timestamp" in meta
    assert "request_id" in meta


def test_health_db_is_connected(client):
    response = client.get("/api/v1/health")
    data = response.json()["data"]
    assert data["db"] == "connected"


def test_health_response_has_request_id_header(client):
    response = client.get("/api/v1/health")
    assert "x-request-id" in response.headers


def test_health_status_degraded_when_agent_engine_down(client):
    """Agent Engine is unreachable in test env, so status should be degraded."""
    response = client.get("/api/v1/health")
    data = response.json()["data"]
    assert data["agent_engine"] == "unreachable"
    assert data["status"] == "degraded"


def test_cors_headers_present(client):
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
