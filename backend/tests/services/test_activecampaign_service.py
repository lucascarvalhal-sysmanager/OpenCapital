from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.core.config import Settings
from app.services.activecampaign_service import (
    ActiveCampaignError,
    ActiveCampaignService,
    ActiveCampaignTransientError,
)


def _make_settings(**overrides) -> Settings:
    defaults = {
        "activecampaign_api_url": "https://test.api-us1.com",
        "activecampaign_api_key": "test-key",
        "activecampaign_welcome_tag_id": "42",
        "activecampaign_temp_password_field_id": "7",
        "firebase_credentials_json": None,
    }
    defaults.update(overrides)
    return Settings(**defaults)


def _mock_response(status_code: int = 200, json_data: dict | None = None) -> httpx.Response:
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    resp.text = ""
    return resp


# -------------------------------------------------------------------
# create_or_update_contact
# -------------------------------------------------------------------


class TestCreateOrUpdateContact:
    def test_success(self):
        svc = ActiveCampaignService(settings=_make_settings())
        mock_resp = _mock_response(200, {"contact": {"id": "123"}})

        with patch("app.services.activecampaign_service.httpx.Client") as MockClient:
            client_instance = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client_instance)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client_instance.request.return_value = mock_resp

            contact_id = svc.create_or_update_contact(email="user@test.com", first_name="User")

        assert contact_id == "123"
        client_instance.request.assert_called_once()
        call_args = client_instance.request.call_args
        assert call_args[0] == ("POST", "/contact/sync")
        assert call_args[1]["json"]["contact"]["email"] == "user@test.com"

    def test_missing_contact_id_raises(self):
        svc = ActiveCampaignService(settings=_make_settings())
        mock_resp = _mock_response(200, {"contact": {}})

        with patch("app.services.activecampaign_service.httpx.Client") as MockClient:
            client_instance = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client_instance)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client_instance.request.return_value = mock_resp

            with pytest.raises(ActiveCampaignError, match="No contact ID"):
                svc.create_or_update_contact(email="user@test.com")


# -------------------------------------------------------------------
# send_welcome_email
# -------------------------------------------------------------------


class TestSendWelcomeEmail:
    def test_success_flow(self):
        svc = ActiveCampaignService(settings=_make_settings())

        contact_resp = _mock_response(200, {"contact": {"id": "55"}})
        field_resp = _mock_response(200, {"fieldValue": {"id": "1"}})
        tag_resp = _mock_response(200, {"contactTag": {"id": "1"}})

        call_count = 0
        responses = [contact_resp, field_resp, tag_resp]

        def side_effect(*_args, **_kwargs):
            nonlocal call_count
            resp = responses[call_count]
            call_count += 1
            return resp

        with patch("app.services.activecampaign_service.httpx.Client") as MockClient:
            client_instance = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client_instance)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client_instance.request.side_effect = side_effect

            result = svc.send_welcome_email(
                email="new@test.com",
                temporary_password="abc123",
                user_name="New User",
            )

        assert result["contact_id"] == "55"
        assert result["tag_id"] == "42"
        assert client_instance.request.call_count == 3

    def test_no_tag_or_field_configured(self):
        svc = ActiveCampaignService(
            settings=_make_settings(
                activecampaign_welcome_tag_id=None,
                activecampaign_temp_password_field_id=None,
            )
        )

        contact_resp = _mock_response(200, {"contact": {"id": "99"}})

        with patch("app.services.activecampaign_service.httpx.Client") as MockClient:
            client_instance = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client_instance)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client_instance.request.return_value = contact_resp

            result = svc.send_welcome_email(
                email="no-tag@test.com",
                temporary_password="xyz",
            )

        assert result["contact_id"] == "99"
        assert result["tag_id"] is None
        # Only contact/sync call, no field or tag calls
        assert client_instance.request.call_count == 1


# -------------------------------------------------------------------
# Retry behavior
# -------------------------------------------------------------------


class TestRetryBehavior:
    def test_retry_on_500_then_success(self):
        svc = ActiveCampaignService(settings=_make_settings())

        error_resp = _mock_response(500)
        error_resp.text = "Internal Server Error"
        success_resp = _mock_response(200, {"contact": {"id": "77"}})

        call_count = 0

        def side_effect(*_args, **_kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return error_resp
            return success_resp

        with patch("app.services.activecampaign_service.httpx.Client") as MockClient:
            client_instance = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client_instance)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client_instance.request.side_effect = side_effect

            contact_id = svc.create_or_update_contact(email="retry@test.com")

        assert contact_id == "77"
        assert call_count == 2

    def test_exhausted_retries_raises_transient(self):
        svc = ActiveCampaignService(settings=_make_settings())

        error_resp = _mock_response(502)
        error_resp.text = "Bad Gateway"

        with patch("app.services.activecampaign_service.httpx.Client") as MockClient:
            client_instance = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client_instance)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client_instance.request.return_value = error_resp

            with pytest.raises(ActiveCampaignTransientError):
                svc.create_or_update_contact(email="fail@test.com")

        # 3 attempts total (initial + 2 retries)
        assert client_instance.request.call_count == 3

    def test_4xx_does_not_retry(self):
        svc = ActiveCampaignService(settings=_make_settings())

        error_resp = _mock_response(422)
        error_resp.text = "Unprocessable Entity"

        with patch("app.services.activecampaign_service.httpx.Client") as MockClient:
            client_instance = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client_instance)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client_instance.request.return_value = error_resp

            with pytest.raises(ActiveCampaignError):
                svc.create_or_update_contact(email="bad@test.com")

        # Only 1 attempt — no retries on 4xx
        assert client_instance.request.call_count == 1

    def test_timeout_retries(self):
        svc = ActiveCampaignService(settings=_make_settings())

        success_resp = _mock_response(200, {"contact": {"id": "88"}})
        call_count = 0

        def side_effect(*_args, **_kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise httpx.ConnectTimeout("connection timeout")
            return success_resp

        with patch("app.services.activecampaign_service.httpx.Client") as MockClient:
            client_instance = MagicMock()
            MockClient.return_value.__enter__ = MagicMock(return_value=client_instance)
            MockClient.return_value.__exit__ = MagicMock(return_value=False)
            client_instance.request.side_effect = side_effect

            contact_id = svc.create_or_update_contact(email="timeout@test.com")

        assert contact_id == "88"
        assert call_count == 2


# -------------------------------------------------------------------
# Integration: email failure does not block account creation
# -------------------------------------------------------------------


class TestGracefulDegradation:
    def test_email_failure_does_not_block_purchase(self):
        """Verify that when email sending fails, the purchase still succeeds."""
        from types import SimpleNamespace

        from app.schemas.webhook import HotmartWebhookEvent
        from app.services.auth_service import HotmartWebhookService

        class FailingEmailSender:
            def send_initial_credentials(self, *, email: str, temporary_password: str, request_id: str) -> None:
                raise ConnectionError("ActiveCampaign unreachable")

        class FakeAuthClient:
            class UserNotFoundError(Exception):
                pass

            def __init__(self):
                self.by_email = {}
                self.by_uid = {}
                self.created_users = []
                self.claims_updates = []

            def get_user_by_email(self, email):
                user = self.by_email.get(email)
                if not user:
                    raise self.UserNotFoundError()
                return user

            def create_user(self, *, email, display_name=None, password):
                user = SimpleNamespace(uid=f"uid-{len(self.by_uid) + 1}", email=email, custom_claims={})
                self.by_email[email] = user
                self.by_uid[user.uid] = user
                self.created_users.append(email)
                return user

            def set_custom_user_claims(self, uid, claims):
                user = self.by_uid[uid]
                user.custom_claims = dict(claims)
                self.claims_updates.append((uid, dict(claims)))

        class FakeDoc:
            def __init__(self, path, store):
                self.path = path
                self.store = store

            def create(self, payload):
                if self.path in self.store:
                    raise RuntimeError("AlreadyExists")
                self.store[self.path] = dict(payload)

            def set(self, payload, merge=False):
                current = self.store.get(self.path, {})
                self.store[self.path] = {**current, **payload} if merge else dict(payload)

            def collection(self, name):
                return FakeCollection(f"{self.path}/{name}", self.store)

        class FakeCollection:
            def __init__(self, prefix, store):
                self.prefix = prefix
                self.store = store

            def document(self, doc_id):
                return FakeDoc(f"{self.prefix}/{doc_id}", self.store)

        class FakeDB:
            def __init__(self):
                self.store = {}

            def collection(self, name):
                return FakeCollection(name, self.store)

        auth_client = FakeAuthClient()
        db = FakeDB()
        email_sender = FailingEmailSender()

        service = HotmartWebhookService(
            auth_client=auth_client, db_client=db, email_sender=email_sender
        )

        event = HotmartWebhookEvent.model_validate(
            {
                "request_id": "req-fail-email",
                "event": "PURCHASE_APPROVED",
                "buyer": {"email": "fail-email@test.com", "name": "Test"},
                "subscription_id": "sub-1",
            }
        )

        # Should NOT raise — graceful degradation
        result = service.process_hotmart_event(event, request_id="req-fail-email")

        assert result["status"] == "processed"
        assert result["duplicate"] is False
        assert auth_client.created_users == ["fail-email@test.com"]
        assert any(c["subscription"] == "active" for _, c in auth_client.claims_updates)
