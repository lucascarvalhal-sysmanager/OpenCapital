from sqlmodel import SQLModel, Session, delete
from starlette.websockets import WebSocketDisconnect

from app.core.database import engine
from app.core.security import hash_password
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


def test_ws_realtime_requires_token(client):
    _reset_state()
    try:
        with client.websocket_connect("/api/v1/ws/agents"):
            assert False, "Expected websocket close due missing token"
    except WebSocketDisconnect as exc:
        assert exc.code == 1008


def test_ws_realtime_streams_updates_for_trader(client):
    _reset_state()
    _create_user("trader@example.com")
    token = _login_and_unlock(client, "trader@example.com")

    with client.websocket_connect(f"/api/v1/ws/agents?token={token}") as websocket:
        message = websocket.receive_json()
        assert message["type"] == "agent_update"
        assert "timestamp" in message
        assert message["data"]["status"] == "connected"
        assert message["data"]["recommendation"].startswith("Atualizacao em tempo real #")
        assert message["data"]["result"] == "pending"
