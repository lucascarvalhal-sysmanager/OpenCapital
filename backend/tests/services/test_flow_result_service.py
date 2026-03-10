"""Tests for flow result service."""
from __future__ import annotations

import base64
from datetime import datetime
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from app.services.flow_result_service import FlowResultService


class FakeDocSnapshot:
    """Snapshot returned by FakeDocRef.get()."""
    def __init__(self, data: dict[str, Any] | None = None):
        self.exists = data is not None
        self._data = data

    def to_dict(self) -> dict[str, Any] | None:
        return self._data


class FakeDocRef:
    def __init__(self, doc_id: str = "result-123"):
        self.id = doc_id
        self._data: dict[str, Any] = {}
        self._stored: dict[str, Any] | None = None  # for get() simulation

    def set(self, data: dict[str, Any]) -> None:
        self._data = data

    def get(self) -> FakeDocSnapshot:
        return FakeDocSnapshot(self._stored)

    def update(self, data: dict[str, Any]) -> None:
        if self._stored:
            self._stored.update(data)


class FakeDoc:
    def __init__(self, data: dict[str, Any]):
        self._data = data

    def to_dict(self) -> dict[str, Any]:
        return self._data


class FakeQuery:
    def __init__(self, docs: list[dict[str, Any]]):
        self._docs = docs

    def where(self, *args, **kwargs):
        return self

    def order_by(self, *args, **kwargs):
        return self

    def offset(self, n: int):
        self._offset = n
        return self

    def limit(self, n: int):
        self._limit = n
        return self

    def stream(self):
        start = getattr(self, "_offset", 0)
        end = start + getattr(self, "_limit", len(self._docs))
        return [FakeDoc(d) for d in self._docs[start:end]]


class FakeCollection:
    def __init__(self, docs: list[dict[str, Any]] | None = None):
        self._docs = docs or []
        self._doc_ref = FakeDocRef()
        self._doc_refs: dict[str, FakeDocRef] = {}

    def document(self, doc_id: str | None = None):
        if doc_id and doc_id in self._doc_refs:
            return self._doc_refs[doc_id]
        if doc_id:
            ref = FakeDocRef(doc_id)
            self._doc_refs[doc_id] = ref
            return ref
        return self._doc_ref

    def where(self, *args, **kwargs):
        return FakeQuery(self._docs)


class FakeDB:
    def __init__(self, docs: list[dict[str, Any]] | None = None):
        self._collection = FakeCollection(docs)

    def collection(self, name: str):
        return self._collection


@pytest.fixture
def fake_bucket():
    blob = MagicMock()
    blob.upload_from_string = MagicMock()
    blob.generate_signed_url = MagicMock(return_value="https://signed-url.example.com/img.png")

    bucket = MagicMock()
    bucket.blob = MagicMock(return_value=blob)
    return bucket


def test_save_result_without_image(fake_bucket):
    db = FakeDB()
    service = FlowResultService(db_client=db)

    with patch("app.services.flow_result_service.get_storage_bucket", return_value=fake_bucket):
        result_id = service.save_result(
            user_id="user-1",
            agent_slug="print-and-trade",
            agent_name="Print & Trade",
            user_input="Analisar",
            result_kind="structured_json",
            result_data={"decision": "compra", "probability": 78},
            renderer_key="trade_card",
            duration_ms=5000,
            request_id="req-1",
        )

    assert result_id == "result-123"
    saved = db._collection._doc_ref._data
    assert saved["userId"] == "user-1"
    assert saved["agentSlug"] == "print-and-trade"
    assert saved["resultKind"] == "structured_json"
    assert saved["resultData"]["decision"] == "compra"
    assert "imageStoragePath" not in saved


def test_save_result_with_image(fake_bucket):
    db = FakeDB()
    service = FlowResultService(db_client=db)
    image_b64 = base64.b64encode(b"fake-png-bytes").decode()

    with patch("app.services.flow_result_service.get_storage_bucket", return_value=fake_bucket):
        result_id = service.save_result(
            user_id="user-1",
            agent_slug="print-and-trade",
            agent_name="Print & Trade",
            user_input="Analisar",
            result_kind="structured_json",
            result_data={"decision": "compra"},
            image_base64=image_b64,
        )

    assert result_id == "result-123"
    saved = db._collection._doc_ref._data
    assert saved["imageStoragePath"] == "flow-results/user-1/result-123.png"
    fake_bucket.blob.assert_called_with("flow-results/user-1/result-123.png")
    fake_bucket.blob().upload_from_string.assert_called_once()


def test_save_result_truncates_long_input(fake_bucket):
    db = FakeDB()
    service = FlowResultService(db_client=db)
    long_input = "A" * 600

    with patch("app.services.flow_result_service.get_storage_bucket", return_value=fake_bucket):
        service.save_result(
            user_id="user-1",
            agent_slug="test",
            agent_name="Test",
            user_input=long_input,
            result_kind="markdown",
            result_data="ok",
        )

    saved = db._collection._doc_ref._data
    assert len(saved["input"]) < 600
    assert saved["input"].endswith("...[truncado]")


def test_list_results_returns_paginated(fake_bucket):
    docs = [
        {
            "id": f"r-{i}",
            "agentSlug": "test",
            "agentName": "Test",
            "input": "hi",
            "resultKind": "markdown",
            "resultData": f"result {i}",
            "rendererKey": None,
            "durationMs": 1000,
            "createdAt": datetime(2026, 3, 10, i, 0, 0),
        }
        for i in range(5)
    ]
    db = FakeDB(docs)
    service = FlowResultService(db_client=db)

    with patch("app.services.flow_result_service.get_storage_bucket", return_value=fake_bucket):
        result = service.list_results(
            user_id="user-1",
            agent_slug="test",
            page=1,
            page_size=3,
        )

    assert len(result["items"]) == 3
    assert result["page"] == 1
    assert result["page_size"] == 3
    assert result["has_next"] is True


def test_list_results_generates_signed_url_for_image(fake_bucket):
    docs = [
        {
            "id": "r-1",
            "agentSlug": "test",
            "agentName": "Test",
            "input": "hi",
            "resultKind": "markdown",
            "resultData": "ok",
            "rendererKey": None,
            "durationMs": 1000,
            "createdAt": datetime(2026, 3, 10),
            "imageStoragePath": "flow-results/user-1/r-1.png",
        }
    ]
    db = FakeDB(docs)
    service = FlowResultService(db_client=db)

    with patch("app.services.flow_result_service.get_storage_bucket", return_value=fake_bucket):
        result = service.list_results(user_id="user-1", agent_slug="test")

    assert result["items"][0]["imageUrl"] == "https://signed-url.example.com/img.png"


def test_list_results_no_image_returns_null_url(fake_bucket):
    docs = [
        {
            "id": "r-1",
            "agentSlug": "test",
            "agentName": "Test",
            "input": "hi",
            "resultKind": "markdown",
            "resultData": "ok",
            "rendererKey": None,
            "durationMs": 1000,
            "createdAt": datetime(2026, 3, 10),
        }
    ]
    db = FakeDB(docs)
    service = FlowResultService(db_client=db)

    with patch("app.services.flow_result_service.get_storage_bucket", return_value=fake_bucket):
        result = service.list_results(user_id="user-1", agent_slug="test")

    assert result["items"][0]["imageUrl"] is None


# --- Feedback tests ---


def test_submit_feedback_success():
    db = FakeDB()
    service = FlowResultService(db_client=db)
    # Prepare a stored doc for get()
    ref = db._collection.document("r-1")
    ref._stored = {"id": "r-1", "userId": "user-1", "agentSlug": "test"}

    result = service.submit_feedback(
        result_id="r-1",
        user_id="user-1",
        outcome="hit",
        rating=5,
        comment="Acertou em cheio!",
    )

    assert "feedback" in result
    assert result["feedback"]["outcome"] == "hit"
    assert result["feedback"]["rating"] == 5
    assert result["feedback"]["comment"] == "Acertou em cheio!"


def test_submit_feedback_not_found():
    db = FakeDB()
    service = FlowResultService(db_client=db)
    # ref._stored is None by default → doc.exists == False

    result = service.submit_feedback(
        result_id="nonexistent",
        user_id="user-1",
        outcome="miss",
        rating=2,
    )

    assert result == {"error": "not_found"}


def test_submit_feedback_wrong_user():
    db = FakeDB()
    service = FlowResultService(db_client=db)
    ref = db._collection.document("r-1")
    ref._stored = {"id": "r-1", "userId": "other-user", "agentSlug": "test"}

    result = service.submit_feedback(
        result_id="r-1",
        user_id="user-1",
        outcome="hit",
        rating=4,
    )

    assert result == {"error": "not_found"}


def test_submit_feedback_already_submitted():
    db = FakeDB()
    service = FlowResultService(db_client=db)
    ref = db._collection.document("r-1")
    ref._stored = {
        "id": "r-1",
        "userId": "user-1",
        "agentSlug": "test",
        "feedback": {"outcome": "hit", "rating": 5, "comment": ""},
    }

    result = service.submit_feedback(
        result_id="r-1",
        user_id="user-1",
        outcome="miss",
        rating=1,
    )

    assert result == {"error": "already_submitted"}


def test_list_results_includes_feedback(fake_bucket):
    docs = [
        {
            "id": "r-1",
            "agentSlug": "test",
            "agentName": "Test",
            "input": "hi",
            "resultKind": "structured_json",
            "resultData": {"decision": "compra"},
            "rendererKey": "trade_card",
            "durationMs": 2000,
            "createdAt": datetime(2026, 3, 10),
            "feedback": {"outcome": "hit", "rating": 4, "comment": "bom"},
        }
    ]
    db = FakeDB(docs)
    service = FlowResultService(db_client=db)

    with patch("app.services.flow_result_service.get_storage_bucket", return_value=fake_bucket):
        result = service.list_results(user_id="user-1", agent_slug="test")

    item = result["items"][0]
    assert item["feedback"] is not None
    assert item["feedback"]["outcome"] == "hit"
    assert item["feedback"]["rating"] == 4
