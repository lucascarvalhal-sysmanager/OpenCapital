from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sqlmodel import SQLModel, Session, delete, select

from app.core.config import settings
from app.core.database import engine
from app.core.redis import get_redis
from app.core.security import hash_password, hash_refresh_token
from app.models.refresh_token import RefreshToken
from app.models.lgpd_request import LgpdRequest
from app.models.terms_acceptance import TermsAcceptance
from app.models.user import User
from app.services.auth_service import accept_terms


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
    export_dir = Path("privacy_exports")
    if export_dir.exists():
        for path in export_dir.glob("*"):
            if path.is_file():
                path.unlink()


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
    assert body["data"]["requiresTermsAcceptance"] is True
    assert body["data"]["requiresAssessment"] is True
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
    assert body["data"]["requiresTermsAcceptance"] is True
    assert body["data"]["requiresAssessment"] is True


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


def test_accept_terms_requires_both_consents(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")

    response = client.post(
        "/api/v1/auth/terms/accept",
        json={"acceptedTerms": True, "acceptedPrivacy": False},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "TERMS_VALIDATION_ERROR"


def test_accept_terms_accepts_snake_case_payload(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")

    response = client.post(
        "/api/v1/auth/terms/accept",
        json={"accepted_terms": True, "accepted_privacy": True},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None
    assert body["data"]["requiresTermsAcceptance"] is False


def test_accept_terms_persists_versions_and_removes_requirement(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")

    accepted = client.post(
        "/api/v1/auth/terms/accept",
        json={"acceptedTerms": True, "acceptedPrivacy": True},
        headers={"X-CSRF-Token": csrf},
    )
    assert accepted.status_code == 200
    body = accepted.json()
    assert body["data"]["status"] == "accepted"
    assert body["data"]["requiresTermsAcceptance"] is False

    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == "trader@example.com")).one()
        record = session.exec(select(TermsAcceptance).where(TermsAcceptance.user_id == user.id)).one()
        assert record.terms_version == settings.terms_version
        assert record.privacy_version == settings.privacy_policy_version

    status = client.get("/api/v1/auth/session-status")
    assert status.status_code == 200
    assert status.json()["data"]["requiresTermsAcceptance"] is False


def test_accept_terms_is_idempotent_for_same_version(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")

    first = client.post(
        "/api/v1/auth/terms/accept",
        json={"acceptedTerms": True, "acceptedPrivacy": True},
        headers={"X-CSRF-Token": csrf},
    )
    second = client.post(
        "/api/v1/auth/terms/accept",
        json={"acceptedTerms": True, "acceptedPrivacy": True},
        headers={"X-CSRF-Token": csrf},
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["data"]["status"] == "duplicate"


def test_accept_terms_requires_reacceptance_when_version_changes(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")

    accepted = client.post(
        "/api/v1/auth/terms/accept",
        json={"acceptedTerms": True, "acceptedPrivacy": True},
        headers={"X-CSRF-Token": csrf},
    )
    assert accepted.status_code == 200

    old_terms = settings.terms_version
    old_privacy = settings.privacy_policy_version
    settings.terms_version = "2026-03-04.2"
    settings.privacy_policy_version = "2026-03-04.2"
    try:
        status = client.get("/api/v1/auth/session-status")
        assert status.status_code == 200
        assert status.json()["data"]["requiresTermsAcceptance"] is True

        reaccepted = client.post(
            "/api/v1/auth/terms/accept",
            json={"acceptedTerms": True, "acceptedPrivacy": True},
            headers={"X-CSRF-Token": csrf},
        )
        assert reaccepted.status_code == 200
        assert reaccepted.json()["data"]["status"] == "accepted"

        with Session(engine) as session:
            user = session.exec(select(User).where(User.email == "trader@example.com")).one()
            records = session.exec(
                select(TermsAcceptance).where(TermsAcceptance.user_id == user.id)
            ).all()
            assert len(records) == 2
    finally:
        settings.terms_version = old_terms
        settings.privacy_policy_version = old_privacy


def test_accept_terms_is_idempotent_under_concurrency(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    refresh_token = login.cookies.get("refresh_token")
    assert refresh_token

    def _worker(request_id: str) -> str:
        with Session(engine) as session:
            result = accept_terms(
                session=session,
                refresh_token=refresh_token,
                accepted_terms=True,
                accepted_privacy=True,
                request_id=request_id,
            )
            return result["status"]

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(_worker, ["req-a", "req-b"]))

    assert sorted(outcomes) == ["accepted", "duplicate"]


def test_assessment_submit_sets_level_and_unblocks_requirement(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")

    client.post(
        "/api/v1/auth/terms/accept",
        json={"acceptedTerms": True, "acceptedPrivacy": True},
        headers={"X-CSRF-Token": csrf},
    )
    submitted = client.post(
        "/api/v1/auth/assessment/submit",
        json={"experienceYears": 0, "marketKnowledge": 1, "riskTolerance": 1},
        headers={"X-CSRF-Token": csrf},
    )
    assert submitted.status_code == 200
    submitted_body = submitted.json()
    assert submitted_body["error"] is None
    assert "meta" in submitted_body
    assert submitted_body["data"]["level"] == "iniciante"
    assert submitted_body["data"]["educationContentLevel"] == "iniciante"
    assert submitted_body["data"]["requiresAssessment"] is False

    status = client.get("/api/v1/auth/session-status")
    assert status.status_code == 200
    body = status.json()
    assert body["error"] is None
    assert "meta" in body
    assert body["data"]["requiresAssessment"] is False
    assert body["data"]["requiresTermsAcceptance"] is False


def test_assessment_can_be_redone(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")

    client.post(
        "/api/v1/auth/terms/accept",
        json={"acceptedTerms": True, "acceptedPrivacy": True},
        headers={"X-CSRF-Token": csrf},
    )
    first = client.post(
        "/api/v1/auth/assessment/submit",
        json={"experienceYears": 1, "marketKnowledge": 2, "riskTolerance": 2},
        headers={"X-CSRF-Token": csrf},
    )
    second = client.post(
        "/api/v1/auth/assessment/submit",
        json={"experienceYears": 5, "marketKnowledge": 5, "riskTolerance": 5},
        headers={"X-CSRF-Token": csrf},
    )
    assert first.status_code == 200
    assert second.status_code == 200
    second_body = second.json()
    assert second_body["error"] is None
    assert "meta" in second_body
    assert second_body["data"]["level"] == "avancado"
    assert second_body["data"]["educationContentLevel"] == "avancado"


def test_assessment_state_endpoint_returns_payload(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")

    client.post(
        "/api/v1/auth/terms/accept",
        json={"acceptedTerms": True, "acceptedPrivacy": True},
        headers={"X-CSRF-Token": csrf},
    )
    client.post(
        "/api/v1/auth/assessment/submit",
        json={"experienceYears": 2, "marketKnowledge": 3, "riskTolerance": 3},
        headers={"X-CSRF-Token": csrf},
    )

    state = client.get("/api/v1/auth/assessment")
    assert state.status_code == 200
    body = state.json()
    assert body["error"] is None
    assert "meta" in body
    assert body["data"]["level"] == "intermediario"
    assert body["data"]["modePreference"] == "guiado"
    assert body["data"]["educationContentLevel"] == "intermediario"
    assert body["data"]["requiresAssessment"] is False


def test_assessment_submit_requires_terms_acceptance(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")

    response = client.post(
        "/api/v1/auth/assessment/submit",
        json={"experienceYears": 2, "marketKnowledge": 3, "riskTolerance": 3},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 403
    body = response.json()
    assert body["error"]["code"] == "TERMS_ACCEPTANCE_REQUIRED"
    assert "meta" in body


def test_privacy_status_export_and_download_flow(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")
    assert csrf

    status_before = client.get("/api/v1/auth/privacy/status")
    assert status_before.status_code == 200
    status_before_body = status_before.json()
    assert status_before_body["error"] is None
    assert "meta" in status_before_body
    assert status_before_body["data"]["requests"] == []

    requested = client.post(
        "/api/v1/auth/privacy/export",
        headers={"X-CSRF-Token": csrf},
    )
    assert requested.status_code == 200
    requested_body = requested.json()
    assert requested_body["error"] is None
    assert "meta" in requested_body
    assert requested_body["data"]["status"] == "accepted"
    export_request = requested_body["data"]["request"]
    assert export_request["type"] == "export"
    assert export_request["download_available"] is True

    listed = client.get("/api/v1/auth/privacy/status")
    assert listed.status_code == 200
    listed_body = listed.json()
    assert listed_body["error"] is None
    assert "meta" in listed_body
    assert len(listed_body["data"]["requests"]) == 1

    request_id = export_request["id"]
    download = client.get(f"/api/v1/auth/privacy/export/{request_id}/download")
    assert download.status_code == 200
    download_body = download.json()
    assert download_body["error"] is None
    assert "meta" in download_body
    payload = download_body["data"]
    assert payload["requestId"] == request_id
    assert payload["fileName"].endswith(".json")
    assert payload["contentType"] == "application/json"
    assert payload["contentBase64"]


def test_privacy_export_download_expires(client):
    _reset_state()
    _create_user()
    login = client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")
    assert csrf

    requested = client.post("/api/v1/auth/privacy/export", headers={"X-CSRF-Token": csrf})
    assert requested.status_code == 200
    request_id = requested.json()["data"]["request"]["id"]

    with Session(engine) as session:
        export_request = session.exec(select(LgpdRequest).where(LgpdRequest.id == request_id)).one()
        export_request.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        session.commit()

    expired = client.get(f"/api/v1/auth/privacy/export/{request_id}/download")
    assert expired.status_code == 410
    body = expired.json()
    assert body["error"]["code"] == "EXPORT_EXPIRED"
    assert "meta" in body


def test_privacy_export_download_enforces_ownership(client):
    _reset_state()
    _create_user(email="owner@example.com")
    login_owner = client.post("/api/v1/auth/login", json={"email": "owner@example.com", "password": "StrongPass123!"})
    owner_csrf = login_owner.cookies.get("csrf_token")
    owner_refresh = login_owner.cookies.get("refresh_token")
    assert owner_csrf and owner_refresh

    export_resp = client.post("/api/v1/auth/privacy/export", headers={"X-CSRF-Token": owner_csrf})
    owner_request_id = export_resp.json()["data"]["request"]["id"]

    _create_user(email="other@example.com")
    login_other = client.post("/api/v1/auth/login", json={"email": "other@example.com", "password": "StrongPass123!"})
    other_refresh = login_other.cookies.get("refresh_token")
    assert other_refresh
    client.cookies.set("refresh_token", other_refresh)

    forbidden = client.get(f"/api/v1/auth/privacy/export/{owner_request_id}/download")
    assert forbidden.status_code == 403
    body = forbidden.json()
    assert body["error"]["code"] == "FORBIDDEN"
    assert "meta" in body

    client.cookies.set("refresh_token", owner_refresh)


def test_privacy_delete_anonymizes_user_and_revokes_access(client):
    _reset_state()
    _create_user(email="delete-me@example.com", password="StrongPass123!")
    login = client.post("/api/v1/auth/login", json={"email": "delete-me@example.com", "password": "StrongPass123!"})
    csrf = login.cookies.get("csrf_token")
    assert csrf

    deletion = client.post("/api/v1/auth/privacy/delete", headers={"X-CSRF-Token": csrf})
    assert deletion.status_code == 200
    body = deletion.json()
    assert body["error"] is None
    assert "meta" in body
    assert body["data"]["status"] == "accepted"
    assert body["data"]["request"]["type"] == "deletion"
    assert body["data"]["processingDeadline"]

    with Session(engine) as session:
        user = session.exec(select(User).where(User.full_name == "Deleted User")).first()
        assert user is not None
        assert user.is_active is False
        assert user.full_name == "Deleted User"
        assert user.email.endswith("@anon.local")
        assert user.assessment_level is None

    session_status = client.get("/api/v1/auth/session-status")
    assert session_status.status_code in {401, 403}
    assert session_status.json()["error"]["code"] in {"UNAUTHORIZED", "ACCESS_REVOKED"}
