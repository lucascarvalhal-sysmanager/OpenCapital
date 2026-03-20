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

    def document(self, doc_id: str):
        payload = self._docs.get(doc_id)
        if payload is None:
            return _FakeDocRef(None, doc_id)
        return _FakeDocRef(payload, doc_id)


class _FakeDocRef:
    def __init__(self, payload: dict | None, doc_id: str) -> None:
        self._payload = payload
        self.id = doc_id

    def get(self):
        if self._payload is None:
            return _FakeGetSnapshot(False, {})
        return _FakeGetSnapshot(True, self._payload)


class _FakeGetSnapshot:
    def __init__(self, exists: bool, payload: dict) -> None:
        self.exists = exists
        self._payload = payload

    def to_dict(self) -> dict:
        return dict(self._payload)


class _FakeDB:
    def __init__(
        self,
        docs: dict[str, dict],
        users: dict[str, dict] | None = None,
        agents: dict[str, dict] | None = None,
        flow_results: dict[str, dict] | None = None,
    ) -> None:
        self._docs = docs
        self._users = users or {}
        self._agents = agents or {}
        self._flow_results = flow_results or {}

    def collection(self, name: str):
        if name == "audit_logs":
            return _FakeCollection(self._docs)
        if name == "users":
            return _FakeCollection(self._users)
        if name == "agent_configs":
            return _FakeCollection(self._agents)
        if name == "agent_registry":
            return _FakeCollection({})
        if name == "flow_results":
            return _FakeCollection(self._flow_results)
        if name == "news":
            return _FakeCollection({})
        raise AssertionError(f"unexpected collection {name}")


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


def test_list_logs_filters_by_agent_slug() -> None:
    service = AdminAuditLogsService(
        db_client=_FakeDB(
            {
                "1": {
                    "id": "1",
                    "timestamp": "2026-03-07T10:00:00+00:00",
                    "agentSlug": "image-analysis",
                    "userId": "user-1",
                    "action": "flow.execute",
                    "status": "success",
                },
                "2": {
                    "id": "2",
                    "timestamp": "2026-03-07T11:00:00+00:00",
                    "agentSlug": "portfolio",
                    "userId": "user-1",
                    "action": "flow.execute",
                    "status": "success",
                },
            }
        )
    )

    payload = service.list_logs(agent_slug="image-analysis")

    assert payload["pagination"]["total"] == 1
    assert payload["logs"][0]["agent_slug"] == "image-analysis"
    assert payload["filters"]["agent_slug"] == "image-analysis"


def test_list_logs_maps_new_flow_fields() -> None:
    service = AdminAuditLogsService(
        db_client=_FakeDB(
            {
                "1": {
                    "id": "1",
                    "timestamp": "2026-03-07T10:00:00+00:00",
                    "agentSlug": "news",
                    "userId": "user-1",
                    "action": "flow.execute",
                    "status": "error",
                    "outputData": {"summary": "resultado"},
                    "durationMs": 450,
                    "errorDetail": "Timeout",
                }
            }
        )
    )

    payload = service.list_logs()
    item = payload["logs"][0]

    assert item["agent_slug"] == "news"
    assert item["output_data"] == {"summary": "resultado"}
    assert item["duration_ms"] == 450
    assert item["error_detail"] == "Timeout"


def test_calculate_cost_usd_short_context() -> None:
    """Short context (prompt <= 128k): input $0.30/1M, output $2.50/1M."""
    cost = AdminAuditLogsService._calculate_cost_usd(
        prompt_tokens=1000, candidates_tokens=500, thoughts_tokens=200,
    )
    expected = (1000 / 1_000_000 * 0.30) + ((500 + 200) / 1_000_000 * 2.50)
    assert abs(cost - expected) < 1e-12


def test_calculate_cost_usd_long_context() -> None:
    """Long context (prompt > 128k): input $0.60/1M, output $5.00/1M."""
    cost = AdminAuditLogsService._calculate_cost_usd(
        prompt_tokens=200_000, candidates_tokens=1000, thoughts_tokens=500,
    )
    expected = (200_000 / 1_000_000 * 0.60) + ((1000 + 500) / 1_000_000 * 5.00)
    assert abs(cost - expected) < 1e-12


def test_calculate_cost_usd_boundary_128k() -> None:
    """Exactly 128k prompt tokens should use short context pricing."""
    cost = AdminAuditLogsService._calculate_cost_usd(
        prompt_tokens=128_000, candidates_tokens=1000, thoughts_tokens=0,
    )
    expected = (128_000 / 1_000_000 * 0.30) + (1000 / 1_000_000 * 2.50)
    assert abs(cost - expected) < 1e-12


def test_extract_token_components_dict() -> None:
    components = AdminAuditLogsService._extract_token_components(
        {"prompt": 100, "candidates": 50, "thoughts": 30, "total": 180}
    )
    assert components == {"prompt": 100, "candidates": 50, "thoughts": 30}


def test_extract_token_components_non_dict() -> None:
    assert AdminAuditLogsService._extract_token_components(12345) == {"prompt": 0, "candidates": 0, "thoughts": 0}
    assert AdminAuditLogsService._extract_token_components(None) == {"prompt": 0, "candidates": 0, "thoughts": 0}


def test_get_metrics_uses_correct_cost_formula() -> None:
    service = AdminAuditLogsService(
        db_client=_FakeDB(
            {
                "1": {
                    "timestamp": "2026-03-07T10:00:00+00:00",
                    "agentSlug": "scout",
                    "userId": "user-1",
                    "action": "flow.execute",
                    "status": "success",
                    "tokens": {"prompt": 10_000, "candidates": 2_000, "thoughts": 500, "total": 12_500},
                },
            }
        )
    )
    metrics = service.get_metrics()
    expected_cost = (10_000 / 1_000_000 * 0.30) + ((2_000 + 500) / 1_000_000 * 2.50)
    assert abs(metrics["summary"]["estimated_cost_usd"] - expected_cost) < 1e-12
    assert abs(metrics["calls_by_agent"][0]["estimated_cost_usd"] - expected_cost) < 1e-12
    assert abs(metrics["top_users"][0]["estimated_cost_usd"] - expected_cost) < 1e-12


def test_get_top_assets_aggregates_by_symbol() -> None:
    service = AdminAuditLogsService(
        db_client=_FakeDB(
            docs={},
            flow_results={
                "fr1": {
                    "agentSlug": "print-and-trade",
                    "resultData": {
                        "signal": {"decision": "compra", "confidence": 85},
                        "market": {"symbol": "PETR4"},
                    },
                },
                "fr2": {
                    "agentSlug": "print-and-trade",
                    "resultData": {
                        "signal": {"decision": "venda", "confidence": 70},
                        "market": {"symbol": "PETR4"},
                    },
                },
                "fr3": {
                    "agentSlug": "print-and-trade",
                    "resultData": {
                        "signal": {"decision": "compra", "confidence": 90},
                        "market": {"symbol": "VALE3"},
                    },
                },
                "fr4": {
                    "agentSlug": "klarifeed-assistant",
                    "resultData": {"summary": "news"},
                },
            },
        )
    )
    result = service.get_top_assets()
    assert result["total_unique"] == 2
    assets = result["assets"]
    assert len(assets) == 2
    # PETR4 has 2 analyses, should be first
    assert assets[0]["symbol"] == "PETR4"
    assert assets[0]["count"] == 2
    assert assets[0]["decisions"]["compra"] == 1
    assert assets[0]["decisions"]["venda"] == 1
    # VALE3 has 1
    assert assets[1]["symbol"] == "VALE3"
    assert assets[1]["count"] == 1
    assert assets[1]["decisions"]["compra"] == 1


def test_list_logs_enriches_agent_and_user_names() -> None:
    service = AdminAuditLogsService(
        db_client=_FakeDB(
            docs={
                "1": {
                    "id": "1",
                    "timestamp": "2026-03-07T10:00:00+00:00",
                    "agentId": "agent-a",
                    "userId": "user-1",
                    "requestId": "req-1",
                    "action": "agent.invoke",
                }
            },
            users={"user-1": {"user_name": "Lucas"}},
            agents={"agent-a": {"name": "Scout IA"}},
        )
    )

    payload = service.list_logs()
    item = payload["logs"][0]
    assert item["agent_name"] == "Scout IA"
    assert item["user_name"] == "Lucas"
