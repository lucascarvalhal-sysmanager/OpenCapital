from datetime import datetime, timezone

from sqlmodel import SQLModel, Session, delete

from app.core.database import engine
from app.core.security import hash_password
from app.models.agent import Agent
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
        session.exec(delete(Agent))
        session.exec(delete(User))
        session.commit()


def _create_user(email: str, role: str = "trader", password: str = "StrongPass123!") -> None:
    with Session(engine) as session:
        session.add(
            User(
                email=email,
                full_name="User",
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


def _seed_agents() -> None:
    now = datetime.now(timezone.utc)
    with Session(engine) as session:
        session.add(
            Agent(
                name="Agente A",
                description="Descricao A",
                status="active",
                action_label="Abrir A",
                markets="b3,indice",
                created_at=now,
                updated_at=now,
            )
        )
        session.add(
            Agent(
                name="Agente B",
                description="Descricao B",
                status="inactive",
                action_label="Em breve",
                markets="cripto",
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()


def test_agents_registry_returns_db_backed_items(client):
    _reset_state()
    _create_user("trader@example.com", role="trader")
    token = _login_and_unlock(client, "trader@example.com")
    _seed_agents()

    response = client.get("/api/v1/agents", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {"data", "error", "meta"}
    assert body["error"] is None
    items = body["data"]["items"]
    assert len(items) == 2
    assert items[0]["name"] == "Agente A"
    assert items[0]["status"] == "active"
    assert items[1]["status"] == "inactive"
    assert isinstance(items[0]["markets"], list)


def test_agents_registry_forbids_non_trader(client):
    _reset_state()
    _create_user("support@example.com", role="suporte")
    token = _login_and_unlock(client, "support@example.com")

    response = client.get("/api/v1/agents", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
