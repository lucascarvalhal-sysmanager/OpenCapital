from __future__ import annotations

from app.services.admin_audit_logs_service import AdminAuditLogsService


class _FakeSnapshot:
    def __init__(self, payload: dict, doc_id: str) -> None:
        self._payload = payload
        self.id = doc_id

    def to_dict(self) -> dict:
        return dict(self._payload)


class _FakeCollection:
    def __init__(self, docs: dict[str, dict]) -> None:
        self._docs = docs

    def stream(self):
        return [_FakeSnapshot(payload, doc_id) for doc_id, payload in self._docs.items()]


class _FakeDB:
    def __init__(self, docs: dict[str, dict]) -> None:
        self._docs = docs

    def collection(self, name: str):
        assert name == "audit_logs"
        return _FakeCollection(self._docs)


def test_list_logs_filters_and_paginates() -> None:
    service = AdminAuditLogsService(
        db_client=_FakeDB(
            {
                "1": {
                    "id": "1",
                    "timestamp": "2026-03-07T10:00:00+00:00",
                    "agentId": "agent-a",
                    "userId": "user-1",
                    "requestId": "req-1",
                    "action": "agent.invoke",
                    "status": "success",
                },
                "2": {
                    "id": "2",
                    "timestamp": "2026-03-07T11:00:00+00:00",
                    "agentId": "agent-a",
                    "userId": "user-2",
                    "requestId": "req-2",
                    "action": "agent.invoke",
                    "status": "success",
                },
                "3": {
                    "id": "3",
                    "timestamp": "2026-03-07T12:00:00+00:00",
                    "agentId": "agent-b",
                    "userId": "user-1",
                    "requestId": "req-3",
                    "action": "agent.feedback",
                    "status": "success",
                },
            }
        )
    )

    payload = service.list_logs(page=1, page_size=1, agent_id="agent-a", action="agent.invoke")

    assert payload["pagination"]["total"] == 2
    assert len(payload["logs"]) == 1
    assert payload["logs"][0]["agent_id"] == "agent-a"
    assert payload["filters"]["action"] == "agent.invoke"


def test_list_logs_sanitizes_sensitive_fields() -> None:
    service = AdminAuditLogsService(
        db_client=_FakeDB(
            {
                "1": {
                    "id": "1",
                    "timestamp": "2026-03-07T10:00:00+00:00",
                    "agentId": "agent-a",
                    "userId": "user-1",
                    "requestId": "req-1",
                    "action": "agent.invoke",
                    "inputData": {"token": "secret-token", "asset": "PETR4"},
                }
            }
        )
    )

    payload = service.list_logs()
    item = payload["logs"][0]
    assert item["input_data"]["token"] == "[REDACTED]"
    assert item["input_data"]["asset"] == "PETR4"
