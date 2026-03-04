from sqlmodel import SQLModel, Session, delete, select

from app.core.config import settings
from app.core.database import engine
from app.core.redis import get_redis
from app.core.security import hash_password
from app.models.refresh_token import RefreshToken
from app.models.terms_acceptance import TermsAcceptance
from app.models.user import User


def _reset_state() -> None:
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.exec(delete(TermsAcceptance))
        session.exec(delete(RefreshToken))
        session.exec(delete(User))
        session.commit()
    try:
        get_redis().flushall()
    except Exception:
        pass


def _create_user(email: str, role: str) -> None:
    with Session(engine) as session:
        user = User(
            email=email,
            full_name=role,
            role=role,
            password_hash=hash_password("StrongPass123!"),
            is_active=True,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        session.add(
            TermsAcceptance(
                user_id=user.id,
                terms_version=settings.terms_version,
                privacy_version=settings.privacy_policy_version,
                accepted_terms=True,
                accepted_privacy=True,
            )
        )
        user.assessment_level = "intermediario"
        user.assessment_mode_preference = "guiado"
        user.assessment_answers_json = (
            '{"experience_years":2,"market_knowledge":3,"risk_tolerance":3}'
        )
        user.assessment_completed_at = user.created_at
        session.add(user)
        session.commit()


def _access_token(client, email: str, role: str) -> str:
    _create_user(email, role)
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPass123!"})
    assert login.status_code == 200
    return login.json()["data"]["accessToken"]


def test_admin_route_forbids_non_admin(client):
    _reset_state()
    token = _access_token(client, "trader-rbac@example.com", "trader")
    response = client.get("/api/v1/admin/ping", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403


def test_admin_route_allows_admin(client):
    _reset_state()
    token = _access_token(client, "admin-rbac@example.com", "admin")
    response = client.get("/api/v1/admin/ping", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200


def test_financial_data_is_scoped_by_user_id(client):
    _reset_state()
    token = _access_token(client, "trader-a@example.com", "trader")
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    user_id = me.json()["data"]["id"]

    portfolio = client.get("/api/v1/trader/portfolio", headers={"Authorization": f"Bearer {token}"})
    assert portfolio.status_code == 200
    for item in portfolio.json()["data"]["positions"]:
        assert item["userId"] == user_id


def test_revoked_user_token_returns_access_revoked(client):
    _reset_state()
    token = _access_token(client, "revoked@example.com", "trader")
    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == "revoked@example.com")).one()
        user.is_active = False
        session.commit()

    response = client.get("/api/v1/trader/portfolio", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ACCESS_REVOKED"


def test_old_access_token_is_invalid_after_auth_version_change(client):
    _reset_state()
    token = _access_token(client, "token-version@example.com", "trader")
    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == "token-version@example.com")).one()
        user.auth_version += 1
        session.commit()

    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ACCESS_REVOKED"


def test_pending_terms_blocks_product_route(client):
    _reset_state()
    with Session(engine) as session:
        session.add(
            User(
                email="pending-terms@example.com",
                full_name="pending",
                role="trader",
                password_hash=hash_password("StrongPass123!"),
                is_active=True,
            )
        )
        session.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "pending-terms@example.com", "password": "StrongPass123!"},
    )
    token = login.json()["data"]["accessToken"]
    response = client.get("/api/v1/trader/portfolio", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "TERMS_ACCEPTANCE_REQUIRED"


def test_pending_assessment_blocks_product_route(client):
    _reset_state()
    with Session(engine) as session:
        user = User(
            email="pending-assessment@example.com",
            full_name="pending-assessment",
            role="trader",
            password_hash=hash_password("StrongPass123!"),
            is_active=True,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        session.add(
            TermsAcceptance(
                user_id=user.id,
                terms_version=settings.terms_version,
                privacy_version=settings.privacy_policy_version,
                accepted_terms=True,
                accepted_privacy=True,
            )
        )
        session.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "pending-assessment@example.com", "password": "StrongPass123!"},
    )
    token = login.json()["data"]["accessToken"]
    response = client.get("/api/v1/trader/portfolio", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ASSESSMENT_REQUIRED"


def test_dashboard_performance_returns_data_and_meta(client):
    _reset_state()
    token = _access_token(client, "trader-dashboard@example.com", "trader")
    response = client.get(
        "/api/v1/trader/dashboard/performance?period=30d",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None
    assert "meta" in body
    assert body["data"]["period"] == "30d"
    assert body["data"]["accuracyRate"] > 0
    assert len(body["data"]["portfolioVsCdi"]) == 30


def test_dashboard_performance_rejects_invalid_period(client):
    _reset_state()
    token = _access_token(client, "trader-dashboard-invalid@example.com", "trader")
    response = client.get(
        "/api/v1/trader/dashboard/performance?period=12d",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "INVALID_PERIOD"
    assert "meta" in body


def test_dashboard_performance_varies_by_user(client):
    _reset_state()
    token_a = _access_token(client, "trader-a-dashboard@example.com", "trader")
    token_b = _access_token(client, "trader-b-dashboard@example.com", "trader")

    response_a = client.get(
        "/api/v1/trader/dashboard/performance?period=30d",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    response_b = client.get(
        "/api/v1/trader/dashboard/performance?period=30d",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert response_a.status_code == 200
    assert response_b.status_code == 200
    data_a = response_a.json()["data"]
    data_b = response_b.json()["data"]
    assert data_a["userId"] != data_b["userId"]
    assert data_a["pnlAbsolute"] != data_b["pnlAbsolute"]
    assert data_a["accuracyRate"] != data_b["accuracyRate"]
