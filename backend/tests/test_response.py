from app.core.response import success_response, error_response


def test_success_response_structure():
    resp = success_response(data={"key": "value"}, request_id="test-123")
    assert resp.data == {"key": "value"}
    assert resp.error is None
    assert resp.meta.request_id == "test-123"
    assert resp.meta.timestamp is not None


def test_error_response_structure():
    resp = error_response(code="NOT_FOUND", detail="Item not found", request_id="test-456")
    assert resp.data is None
    assert resp.error.code == "NOT_FOUND"
    assert resp.error.detail == "Item not found"
    assert resp.meta.request_id == "test-456"


def test_success_response_auto_generates_request_id():
    resp = success_response(data=None)
    assert resp.meta.request_id is not None
    assert len(resp.meta.request_id) > 0
