from sqlmodel import SQLModel, Session, delete
from datetime import datetime, timezone

from app.core.database import engine
from app.core.security import hash_password
from app.models.agent import Agent
from app.models.agent_session import AgentSession
from app.models.refresh_token import RefreshToken
from app.models.terms_acceptance import TermsAcceptance
from app.models.user import User
from app.models.webhook_event import WebhookEvent


def _reset_state() -> None:
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.exec(delete(TermsAcceptance))
        session.exec(delete(RefreshToken))
        session.exec(delete(WebhookEvent))
        session.exec(delete(AgentSession))
        session.exec(delete(Agent))
        session.exec(delete(User))
        session.commit()


def _create_user(email: str, role: str = "trader", password: str = "StrongPass123!") -> None:
    with Session(engine) as session:
        session.add(
            User(
                email=email,
                full_name="Trader",
                role=role,
                password_hash=hash_password(password),
                is_active=True,
            )
        )
        session.commit()


def _login_and_unlock(client, email: str, password: str = "StrongPass123!") -> str:
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    token = login.json()["data"]["accessToken"]
    csrf = login.cookies.get("csrf_token")
    assert csrf

    accepted = client.post(
        "/api/v1/auth/terms/accept",
        json={"acceptedTerms": True, "acceptedPrivacy": True},
        headers={"X-CSRF-Token": csrf},
    )
    assert accepted.status_code == 200

    assessment = client.post(
        "/api/v1/auth/assessment/submit",
        json={"experienceYears": 2, "marketKnowledge": 3, "riskTolerance": 3},
        headers={"X-CSRF-Token": csrf},
    )
    assert assessment.status_code == 200
    return token


def _seed_agent(name: str = "Agente de Analise Tecnica", endpoint: str | None = "https://example.com:query") -> None:
    now = datetime.now(timezone.utc)
    with Session(engine) as session:
        session.add(
            Agent(
                name=name,
                description="Descricao",
                status="active",
                action_label="Abrir",
                markets="b3,indice",
                engine_query_url=endpoint,
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()


def test_agents_invoke_returns_success_payload(client, monkeypatch):
    _reset_state()
    _create_user("trader@example.com")
    _seed_agent()
    token = _login_and_unlock(client, "trader@example.com")

    async def _fake_create_agent_session(*, endpoint, user_id, state, auth_token=None):
        return {
            "sessionId": "sess-1",
            "sessionName": "projects/p/locations/us/reasoningEngines/r/sessions/sess-1",
        }

    async def _fake_invoke_agent(
        *,
        agent_name,
        payload,
        endpoint,
        auth_token=None,
        timeout_seconds=None,
        session_id=None,
        user_id=None,
        state=None,
    ):
        return {"echo": payload, "agent": agent_name, "endpoint": endpoint}

    monkeypatch.setattr("app.api.v1.auth_router.create_agent_session", _fake_create_agent_session)
    monkeypatch.setattr("app.api.v1.auth_router.invoke_agent", _fake_invoke_agent)

    response = client.post(
        "/api/v1/agents/invoke",
        json={"agentName": "Agente de Analise Tecnica", "inputData": {"asset": "PETR4"}},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None
    assert body["data"]["status"] == "success"
    assert body["data"]["result"]["echo"]["asset"] == "PETR4"
    assert body["data"]["result"]["endpoint"] == "https://example.com:query"
    assert body["data"]["sessionId"] == "sess-1"


def test_agents_invoke_returns_degraded_when_unavailable(client, monkeypatch):
    from app.services.agent_engine_service import AgentEngineUnavailableError

    _reset_state()
    _create_user("trader@example.com")
    _seed_agent()
    token = _login_and_unlock(client, "trader@example.com")

    async def _fake_create_agent_session(*, endpoint, user_id, state, auth_token=None):
        return {
            "sessionId": "sess-2",
            "sessionName": "projects/p/locations/us/reasoningEngines/r/sessions/sess-2",
        }

    async def _fake_invoke_agent(
        *,
        agent_name,
        payload,
        endpoint,
        auth_token=None,
        timeout_seconds=None,
        session_id=None,
        user_id=None,
        state=None,
    ):
        raise AgentEngineUnavailableError("down")

    monkeypatch.setattr("app.api.v1.auth_router.create_agent_session", _fake_create_agent_session)
    monkeypatch.setattr("app.api.v1.auth_router.invoke_agent", _fake_invoke_agent)

    response = client.post(
        "/api/v1/agents/invoke",
        json={"agentName": "Agente de Analise Tecnica", "inputData": {"asset": "PETR4"}},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None
    assert body["data"]["status"] == "degraded"
    assert body["data"]["sessionId"] == "sess-2"


def test_agents_invoke_returns_degraded_when_agent_returns_error_payload(client, monkeypatch):
    _reset_state()
    _create_user("trader@example.com")
    _seed_agent()
    token = _login_and_unlock(client, "trader@example.com")

    async def _fake_create_agent_session(*, endpoint, user_id, state, auth_token=None):
        return {
            "sessionId": "sess-3",
            "sessionName": "projects/p/locations/us/reasoningEngines/r/sessions/sess-3",
        }

    async def _fake_invoke_agent(
        *,
        agent_name,
        payload,
        endpoint,
        auth_token=None,
        timeout_seconds=None,
        session_id=None,
        user_id=None,
        state=None,
    ):
        return {"code": 498, "message": "Runner.run_async() got an unexpected keyword argument 'state'"}

    monkeypatch.setattr("app.api.v1.auth_router.create_agent_session", _fake_create_agent_session)
    monkeypatch.setattr("app.api.v1.auth_router.invoke_agent", _fake_invoke_agent)

    response = client.post(
        "/api/v1/agents/invoke",
        json={"agentName": "Agente de Analise Tecnica", "inputData": {"input": {"message": "Beleza?"}}},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None
    assert body["data"]["status"] == "degraded"
    assert body["data"]["sessionId"] == "sess-3"
    assert "unexpected keyword argument" in body["data"]["message"]


def test_agents_invoke_returns_degraded_when_endpoint_not_configured(client):
    _reset_state()
    _create_user("trader@example.com")
    _seed_agent(endpoint=None)
    token = _login_and_unlock(client, "trader@example.com")

    response = client.post(
        "/api/v1/agents/invoke",
        json={"agentName": "Agente de Analise Tecnica", "inputData": {"asset": "PETR4"}},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None
    assert body["data"]["status"] == "degraded"
    assert "endpoint" in body["data"]["message"].lower()


def test_agents_start_session_returns_created_with_user_state(client, monkeypatch):
    _reset_state()
    _create_user("trader@example.com")
    _seed_agent(name="Agente de Recomendacao de Investimentos")
    token = _login_and_unlock(client, "trader@example.com")

    async def _fake_create_agent_session(*, endpoint, user_id, state, auth_token=None):
        return {
            "sessionId": "sess-chat-1",
            "sessionName": "projects/p/locations/us/reasoningEngines/r/sessions/sess-chat-1",
        }

    monkeypatch.setattr("app.api.v1.auth_router.create_agent_session", _fake_create_agent_session)

    response = client.post(
        "/api/v1/agents/sessions",
        json={"agentName": "Agente de Recomendacao de Investimentos"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None
    assert body["data"]["status"] == "created"
    assert body["data"]["sessionId"] == "sess-chat-1"
    assert body["data"]["state"]["userName"] == "Trader"
