from datetime import datetime, timedelta, timezone

from sqlmodel import SQLModel, Session, delete, select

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



def _seed_operations() -> tuple[int, int]:
    from app.models.operation import Operation

    with Session(engine) as session:
        trader = session.exec(select(User).where(User.email == "trader@example.com")).one()
        other = session.exec(select(User).where(User.email == "other@example.com")).one()

        base = datetime(2026, 3, 1, tzinfo=timezone.utc)
        rows = [
            Operation(
                user_id=trader.id,
                occurred_at=base,
                asset="PETR4",
                market="b3",
                operation_type="compra",
                entry_price=30.5,
                exit_price=31.1,
                result_amount=120.0,
                agent_responsible="Agente Tecnico",
                agent_recommendation="Compra no rompimento",
            ),
            Operation(
                user_id=trader.id,
                occurred_at=base + timedelta(days=1),
                asset="WDOFUT",
                market="indice",
                operation_type="venda",
                entry_price=5420,
                exit_price=5450,
                result_amount=-300.0,
                agent_responsible="Agente Fluxo",
                agent_recommendation=None,
            ),
            Operation(
                user_id=trader.id,
                occurred_at=base + timedelta(days=2),
                asset="BTCUSDT",
                market="cripto",
                operation_type="compra",
                entry_price=315000,
                exit_price=321000,
                result_amount=6000.0,
                agent_responsible="Agente Padroes",
                agent_recommendation="Manter por 24h",
            ),
            Operation(
                user_id=other.id,
                occurred_at=base + timedelta(days=1),
                asset="VALE3",
                market="b3",
                operation_type="compra",
                entry_price=58.0,
                exit_price=57.0,
                result_amount=-50.0,
                agent_responsible="Agente Tecnico",
                agent_recommendation="Reavaliar suporte",
            ),
        ]
        session.add_all(rows)
        session.commit()
        return trader.id, other.id



def test_trader_operations_lists_only_owner_data(client):
    _reset_state()
    _create_user("trader@example.com")
    _create_user("other@example.com")
    token = _login_and_unlock(client, "trader@example.com")
    trader_id, _ = _seed_operations()

    response = client.get(
        "/api/v1/trader/operations",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body = response.json()

    assert body["error"] is None
    assert "meta" in body
    assert body["data"]["total"] == 3
    assert body["data"]["totalPages"] == 1
    assert len(body["data"]["items"]) == 3
    assert all(item["userId"] == trader_id for item in body["data"]["items"])



def test_trader_operations_filters_sorts_and_paginates(client):
    _reset_state()
    _create_user("trader@example.com")
    _create_user("other@example.com")
    token = _login_and_unlock(client, "trader@example.com")
    _seed_operations()

    response = client.get(
        "/api/v1/trader/operations?market=b3&result=lucro&sortBy=result&sortOrder=desc&page=1&pageSize=1",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()["data"]

    assert data["total"] == 1
    assert data["page"] == 1
    assert data["pageSize"] == 1
    assert data["totalPages"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["asset"] == "PETR4"
    assert data["items"][0]["result"] > 0



def test_trader_operations_includes_recommendation_when_available(client):
    _reset_state()
    _create_user("trader@example.com")
    _create_user("other@example.com")
    token = _login_and_unlock(client, "trader@example.com")
    _seed_operations()

    response = client.get(
        "/api/v1/trader/operations?asset=PETR4",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    item = response.json()["data"]["items"][0]
    assert item["agentResponsible"] == "Agente Tecnico"
    assert item["agentRecommendation"] == "Compra no rompimento"



def test_trader_operations_export_csv_respects_filters_and_isolation(client):
    _reset_state()
    _create_user("trader@example.com")
    _create_user("other@example.com")
    token = _login_and_unlock(client, "trader@example.com")
    _seed_operations()

    response = client.get(
        "/api/v1/trader/operations/export?market=cripto",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["error"] is None
    assert body["data"]["fileName"].endswith(".csv")
    csv_content = body["data"]["content"]
    assert "BTCUSDT" in csv_content
    assert "VALE3" not in csv_content
    assert "agent_recommendation" in csv_content



def test_trader_operations_rejects_non_trader_role(client):
    _reset_state()
    _create_user("support@example.com", role="suporte")
    token = _login_and_unlock(client, "support@example.com")

    response = client.get(
        "/api/v1/trader/operations",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_operations_routes_keep_response_wrapper_contract(client):
    _reset_state()
    _create_user("trader@example.com")
    _create_user("other@example.com")
    token = _login_and_unlock(client, "trader@example.com")
    _seed_operations()

    listing = client.get(
        "/api/v1/trader/operations",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert listing.status_code == 200
    list_body = listing.json()
    assert set(list_body.keys()) == {"data", "error", "meta"}
    assert list_body["error"] is None
    assert "request_id" in list_body["meta"]

    export = client.get(
        "/api/v1/trader/operations/export",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert export.status_code == 200
    export_body = export.json()
    assert set(export_body.keys()) == {"data", "error", "meta"}
    assert export_body["error"] is None
    assert "content" in export_body["data"]
