from __future__ import annotations

import pytest

from app.core.exceptions import AppException
from app.services.audit_service import AuditService


class _FakeSnapshot:
    def __init__(self, payload: dict | None, doc_id: str) -> None:
        self._payload = payload
        self.id = doc_id
        self.exists = payload is not None

    def to_dict(self) -> dict:
        return dict(self._payload or {})


class _FakeDocRef:
    def __init__(self, collection: _FakeCollection, doc_id: str) -> None:
        self._collection = collection
        self.id = doc_id

    def set(self, data: dict) -> None:
        self._collection._docs[self.id] = dict(data)

    def update(self, data: dict) -> None:
        current = dict(self._collection._docs.get(self.id, {}))
        current.update(data)
        self._collection._docs[self.id] = current

    def get(self) -> _FakeSnapshot:
        return _FakeSnapshot(self._collection._docs.get(self.id), self.id)


class _FakeCollection:
    def __init__(self, docs: dict[str, dict] | None = None) -> None:
        self._docs = docs or {}
        self._counter = 0

    def document(self, doc_id: str | None = None) -> _FakeDocRef:
        if doc_id is None:
            self._counter += 1
            doc_id = f"doc-{self._counter}"
        return _FakeDocRef(self, doc_id)


class _FakeDB:
    def __init__(self) -> None:
        self._collections: dict[str, _FakeCollection] = {}

    def collection(self, name: str) -> _FakeCollection:
        if name not in self._collections:
            self._collections[name] = _FakeCollection()
        return self._collections[name]


def test_record_recommendation_creates_recommendation_and_audit_log() -> None:
    db = _FakeDB()
    service = AuditService(db_client=db)

    recommendation_id = service.record_recommendation(
        user_id="user-1",
        agent_id="agent-1",
        action="agent.invoke",
        input_data={"input": "compra PETR4"},
        decision={"side": "buy"},
        justification="Sinal de tendencia",
        result={"confidence": 0.81},
        request_id="req-1",
    )

    recommendation_doc = db.collection("recommendations").document(recommendation_id).get().to_dict()
    assert recommendation_doc["userId"] == "user-1"
    assert recommendation_doc["agentId"] == "agent-1"

    audit_docs = db.collection("audit_logs")._docs
    assert len(audit_docs) == 1
    only_log = next(iter(audit_docs.values()))
    assert only_log["recommendationId"] == recommendation_id
    assert only_log["requestId"] == "req-1"


def test_submit_feedback_success() -> None:
    db = _FakeDB()
    recommendation_id = "rec-1"
    db.collection("recommendations").document(recommendation_id).set(
        {
            "id": recommendation_id,
            "userId": "user-1",
            "agentId": "agent-1",
        }
    )
    service = AuditService(db_client=db)

    result = service.submit_feedback(
        recommendation_id=recommendation_id,
        agent_id="agent-1",
        user_id="user-1",
        rating=4,
        comment="Bom sinal",
        request_id="req-2",
    )

    assert result["status"] == "saved"
    stored = db.collection("recommendations").document(recommendation_id).get().to_dict()
    assert stored["feedback"]["rating"] == 4
    assert stored["feedback"]["comment"] == "Bom sinal"


def test_log_flow_execution_creates_audit_log() -> None:
    db = _FakeDB()
    service = AuditService(db_client=db)

    audit_id = service.log_flow_execution(
        agent_slug="image-analysis",
        user_id="user-1",
        input_data="Analise minha carteira",
        output_data={"summary": "Resultado da analise"},
        status="success",
        request_id="req-flow-1",
        duration_ms=1200,
    )

    assert audit_id
    audit_doc = db.collection("audit_logs").document(audit_id).get().to_dict()
    assert audit_doc["agentSlug"] == "image-analysis"
    assert audit_doc["userId"] == "user-1"
    assert audit_doc["action"] == "flow.execute"
    assert audit_doc["status"] == "success"
    assert audit_doc["requestId"] == "req-flow-1"
    assert audit_doc["durationMs"] == 1200
    assert audit_doc["errorDetail"] is None


def test_log_flow_execution_truncates_large_input() -> None:
    db = _FakeDB()
    service = AuditService(db_client=db)

    large_input = "x" * 1000
    audit_id = service.log_flow_execution(
        agent_slug="portfolio",
        user_id="user-2",
        input_data=large_input,
        output_data=None,
        status="success",
    )

    audit_doc = db.collection("audit_logs").document(audit_id).get().to_dict()
    assert len(audit_doc["inputData"]) < len(large_input)
    assert audit_doc["inputData"].endswith("...[truncado]")


def test_log_flow_execution_records_error_detail() -> None:
    db = _FakeDB()
    service = AuditService(db_client=db)

    audit_id = service.log_flow_execution(
        agent_slug="news",
        user_id="user-1",
        input_data="test",
        output_data=None,
        status="error",
        duration_ms=50,
        error_detail="Timeout ao chamar runtime",
    )

    audit_doc = db.collection("audit_logs").document(audit_id).get().to_dict()
    assert audit_doc["status"] == "error"
    assert audit_doc["errorDetail"] == "Timeout ao chamar runtime"


def test_submit_feedback_forbidden_for_different_user() -> None:
    db = _FakeDB()
    recommendation_id = "rec-1"
    db.collection("recommendations").document(recommendation_id).set(
        {"id": recommendation_id, "userId": "other-user", "agentId": "agent-1"}
    )
    service = AuditService(db_client=db)

    with pytest.raises(AppException) as exc:
        service.submit_feedback(
            recommendation_id=recommendation_id,
            agent_id="agent-1",
            user_id="user-1",
            rating=3,
            comment="ok",
        )

    assert exc.value.code == "RECOMMENDATION_FEEDBACK_FORBIDDEN"
    assert exc.value.status_code == 403
