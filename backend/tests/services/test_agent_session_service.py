from __future__ import annotations

from app.services.agent_service import AgentService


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

    def get(self) -> _FakeSnapshot:
        return _FakeSnapshot(self._collection._docs.get(self.id), self.id)

    def set(self, data: dict) -> None:
        self._collection._docs[self.id] = dict(data)


class _FakeCollection:
    def __init__(self, docs: dict[str, dict] | None = None) -> None:
        self._docs = docs or {}

    def document(self, doc_id: str | None = None) -> _FakeDocRef:
        assert doc_id is not None
        return _FakeDocRef(self, doc_id)

    def stream(self):
        for doc_id, payload in self._docs.items():
            yield _FakeSnapshot(payload, doc_id)


class _FakeDB:
    def __init__(self) -> None:
        self._collections: dict[str, _FakeCollection] = {
            "agent_configs": _FakeCollection(
                {
                    "agent-1": {
                        "id": "agent-1",
                        "status": "active",
                        "type": "news",
                        "markets": ["B3"],
                        "engine_endpoint": "projects/p/locations/us/reasoningEngines/1",
                        "config": {"timeout_seconds": 1.0},
                    }
                }
            ),
            "users": _FakeCollection(
                {
                    "user-1": {
                        "user_name": "Alex",
                        "investment_profile": "equilibrado",
                        "investment_mode": "medio_prazo",
                        "experience_years": "2_5",
                        "risk_tolerance_level": "medio",
                        "market_knowledge": "intermediario",
                    }
                }
            ),
            "agent_sessions": _FakeCollection({}),
            "recommendations": _FakeCollection({}),
            "audit_logs": _FakeCollection({}),
        }

    def collection(self, name: str) -> _FakeCollection:
        return self._collections[name]


def test_create_or_update_session_is_per_user_and_agent() -> None:
    service = AgentService(db_client=_FakeDB())

    created = service.create_or_update_session(
        agent_id="agent-1",
        caller_uid="user-1",
        user_role="trader",
        subscription="active",
        state_overrides={"runtime": {"asset": "PETR4"}},
    )

    assert created["session_id"] == "user-1__agent-1"
    assert created["state"]["userName"] == "Alex"
    assert created["state"]["investmentProfile"] == "equilibrado"
    assert created["state"]["investmentMode"] == "medio_prazo"
    assert created["state"]["experienceYears"] == "2_5"
    assert created["state"]["riskToleranceLevel"] == "medio"
    assert created["state"]["marketKnowledge"] == "intermediario"
    assert created["state"]["runtime"]["asset"] == "PETR4"


def test_get_session_state_enforces_ownership() -> None:
    service = AgentService(db_client=_FakeDB())
    created = service.create_or_update_session(
        agent_id="agent-1",
        caller_uid="user-1",
        user_role="trader",
        subscription="active",
        state_overrides={},
    )

    state = service.get_session_state(
        session_id=created["session_id"],
        agent_id="agent-1",
        user_id="user-1",
    )
    assert state["userId"] == "user-1"


def test_create_session_supports_conversation_purpose() -> None:
    service = AgentService(db_client=_FakeDB())

    created = service.create_session(
        agent_id="agent-1",
        caller_uid="user-1",
        user_role="trader",
        subscription="active",
        state_overrides={},
        conversation_purpose="Planejar aposentadoria",
    )

    assert created["session_id"].startswith("user-1__agent-1__")
    assert created["name"] == "Sentido da conversa: Planejar aposentadoria"
    assert created["conversation_purpose"] == "Planejar aposentadoria"


def test_list_sessions_filters_deleted() -> None:
    db = _FakeDB()
    service = AgentService(db_client=db)
    created = service.create_session(
        agent_id="agent-1",
        caller_uid="user-1",
        user_role="trader",
        subscription="active",
        conversation_purpose="Carteira de dividendos",
    )
    service.delete_session(
        agent_id="agent-1",
        session_id=created["session_id"],
        caller_uid="user-1",
    )

    listed = service.list_sessions(agent_id="agent-1", caller_uid="user-1")
    assert listed["sessions"] == []


def test_delete_session_marks_deleted() -> None:
    service = AgentService(db_client=_FakeDB())
    created = service.create_session(
        agent_id="agent-1",
        caller_uid="user-1",
        user_role="trader",
        subscription="active",
        conversation_purpose="Swing trade",
    )

    deleted = service.delete_session(
        agent_id="agent-1",
        session_id=created["session_id"],
        caller_uid="user-1",
    )
    assert deleted["deleted"] is True
