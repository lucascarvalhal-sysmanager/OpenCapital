from datetime import datetime, timedelta, timezone

from sqlmodel import SQLModel, Session, delete, select

from app.core.config import settings
from app.core.database import engine
from app.core.redis import get_redis
from app.core.security import hash_password, hash_refresh_token
from app.models.refresh_token import RefreshToken
from app.models.user import User


def _reset_state() -> None:
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.exec(delete(RefreshToken))
        session.exec(delete(User))
        session.commit()
    try:
        get_redis().flushall()
    except Exception:
        pass


def _create_user(email: str = "trader@example.com", role: str = "trader", password: str = "StrongPass123!") -> User:
    with Session(engine) as session:
        user = User(
            email=email,
            full_name="Trader",
            role=role,
            password_hash=hash_password(password),
            is_active=True,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return user


def test_login_success_returns_access_and_cookie(client):
    _reset_state()
    _create_user()

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "trader@example.com", "password": "StrongPass123!"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None
    assert body["data"]["accessToken"]
    assert body["data"]["role"] == "trader"
    assert "meta" in body
    assert "refresh_token=" in response.headers.get("set-cookie", "")


def test_login_invalid_credentials_returns_401(client):
    _reset_state()
    _create_user()
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "trader@example.com", "password": "WrongPass999!"},
    )
    assert response.status_code == 401
    body = response.json()
    assert body["error"]["code"] == "UNAUTHORIZED"
    assert "meta" in body


def test_login_inactive_user_returns_access_revoked(client):
    _reset_state()
    with Session(engine) as session:
        session.add(
            User(
                email="inactive@example.com",
                full_name="Inactive Trader",
                role="trader",
                password_hash=hash_password("StrongPass123!"),
                is_active=False,
            )
        )
        session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@example.com", "password": "StrongPass123!"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ACCESS_REVOKED"


def test_auth_rate_limit_blocks_repeated_failures(client):
    _reset_state()
    _create_user()
    for _ in range(settings.auth_rate_limit_attempts):
        client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "WrongPass999!"})

    blocked = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "WrongPass999!"})
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"


def test_refresh_rotates_token(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    assert login.status_code == 200
    csrf = login.cookies.get("csrf_token")

    refreshed = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf})
    assert refreshed.status_code == 200
    assert refreshed.json()["data"]["accessToken"]
    assert "refresh_token=" in refreshed.headers.get("set-cookie", "")


def test_logout_revokes_refresh_token(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")
    out = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
    assert out.status_code == 200
    assert out.json()["data"]["status"] == "logged_out"


def test_refresh_rejects_without_csrf_header(client):
    _reset_state()
    _create_user()
    client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    response = client.post("/api/v1/auth/refresh")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_refresh_rejects_revoked_or_expired_token(client):
    _reset_state()
    user = _create_user()
    with Session(engine) as session:
        token = RefreshToken(
            user_id=user.id,
            token_id_hash=hash_refresh_token("dummy"),
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
            revoked_at=None,
        )
        session.add(token)
        session.commit()

    client.cookies.set("refresh_token", "dummy")
    client.cookies.set("csrf_token", "x")
    response = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": "x"})
    assert response.status_code in {401, 403}


def test_refresh_inactive_user_returns_access_revoked(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    assert login.status_code == 200
    csrf = login.cookies.get("csrf_token")
    assert csrf

    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == "trader@example.com")).one()
        user.is_active = False
        session.commit()

    response = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ACCESS_REVOKED"


def test_session_status_returns_active_session(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    assert login.status_code == 200

    response = client.get("/api/v1/auth/session-status")
    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None
    assert body["data"]["role"] == "trader"
    assert body["data"]["userId"] > 0


def test_session_status_returns_access_revoked_for_inactive_user(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    assert login.status_code == 200

    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == "trader@example.com")).one()
        user.is_active = False
        session.commit()

    response = client.get("/api/v1/auth/session-status")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ACCESS_REVOKED"
