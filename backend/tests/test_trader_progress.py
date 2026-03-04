from datetime import datetime, timezone

from sqlmodel import SQLModel, Session, delete, select

from app.core.database import engine
from app.core.security import hash_password
from app.models.operation import Operation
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


def _create_user(email: str, role: str = "trader", password: str = "StrongPass123!") -> User:
    with Session(engine) as session:
        user = User(
            email=email,
            full_name=email.split("@")[0],
            role=role,
            password_hash=hash_password(password),
            is_active=True,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return user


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


def _seed_operation(*, user_id: int, result_amount: float) -> None:
    with Session(engine) as session:
        row = Operation(
            user_id=user_id,
            occurred_at=datetime.now(timezone.utc),
            asset="PETR4",
            market="b3",
            operation_type="compra",
            entry_price=30.0,
            exit_price=31.0,
            result_amount=result_amount,
            agent_responsible="Agente Tecnico",
        )
        session.add(row)
        session.commit()


def test_trader_progress_returns_wrapper_and_accessible_payload(client):
    _reset_state()
    user = _create_user("trader@example.com")
    token = _login_and_unlock(client, "trader@example.com")
    _seed_operation(user_id=user.id, result_amount=120.0)

    response = client.get(
        "/api/v1/trader/gamification/progress",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {"data", "error", "meta"}
    assert body["error"] is None

    data = body["data"]
    assert data["userId"] == user.id
    assert data["currentRank"] in {"Trader", "Analista", "Estrategista", "Elite"}
    assert isinstance(data["xpTotal"], int)
    assert 0 <= data["progressPercent"] <= 100
    assert "request_id" in body["meta"]


def test_trader_progress_isolated_by_authenticated_user(client):
    _reset_state()
    trader = _create_user("trader@example.com")
    other = _create_user("other@example.com")
    token = _login_and_unlock(client, "trader@example.com")

    _seed_operation(user_id=trader.id, result_amount=200.0)
    _seed_operation(user_id=trader.id, result_amount=150.0)
    _seed_operation(user_id=other.id, result_amount=9999.0)

    response = client.get(
        "/api/v1/trader/gamification/progress",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()["data"]

    assert data["userId"] == trader.id
    assert data["xpTotal"] < 2000


def test_trader_progress_rank_transition_boundary(client):
    _reset_state()
    trader = _create_user("trader@example.com")
    token = _login_and_unlock(client, "trader@example.com")

    # XP formula: operation(100) + win bonus(50) + pnl bonus(result//10).
    # For result=350 => 100 + 50 + 35 = 185.
    for _ in range(4):
        _seed_operation(user_id=trader.id, result_amount=350.0)

    response = client.get(
        "/api/v1/trader/gamification/progress",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()["data"]

    assert data["xpTotal"] == 740
    assert data["currentRank"] == "Analista"
    assert data["nextRank"] == "Estrategista"
    assert data["xpToNextRank"] == 460
    assert data["nextRankXp"] == 1200


def test_trader_progress_rejects_non_trader_role(client):
    _reset_state()
    _create_user("support@example.com", role="suporte")
    token = _login_and_unlock(client, "support@example.com")

    response = client.get(
        "/api/v1/trader/gamification/progress",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_trader_progress_fallback_without_operations(client):
    _reset_state()
    _create_user("trader@example.com")
    token = _login_and_unlock(client, "trader@example.com")

    response = client.get(
        "/api/v1/trader/gamification/progress",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["xpTotal"] == 0
    assert data["currentRank"] == "Trader"
    assert data["nextRank"] == "Analista"
    assert data["nextRankXp"] == 500
    assert data["xpToNextRank"] == 500
    assert data["progressPercent"] == 0
