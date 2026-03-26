from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app.core.config import Settings
from app.services.sendgrid_service import (
    SendGridError,
    SendGridService,
    SendGridTransientError,
)


def _make_settings(**overrides) -> Settings:
    defaults = {
        "sendgrid_api_key": "SG.test-key",
        "sendgrid_from_email": "noreply@test.com",
        "sendgrid_welcome_template_id": "d-welcome123",
        "sendgrid_reset_template_id": "d-reset456",
        "sendgrid_payment_confirmation_template_id": "d-payment789",
        "sendgrid_login_code_template_id": "d-logincode",
        "sendgrid_device_alert_template_id": "d-device",
        "sendgrid_whatsapp_from": "+5511999999999",
        "firebase_credentials_json": None,
    }
    defaults.update(overrides)
    return Settings(**defaults)


def _mock_response(status_code: int = 202):
    resp = MagicMock()
    resp.status_code = status_code
    resp.body = b""
    resp.headers = {}
    return resp


# -------------------------------------------------------------------
# send_welcome_email
# -------------------------------------------------------------------


class TestSendWelcomeEmail:
    def test_success(self):
        svc = SendGridService(settings=_make_settings())

        with patch("app.services.sendgrid_service.SendGridAPIClient") as MockSG:
            mock_client = MagicMock()
            MockSG.return_value = mock_client
            mock_client.send.return_value = _mock_response(202)

            result = svc.send_welcome_email(email="user@test.com", user_name="Alex")

        assert result["status"] == "sent"
        assert result["template_id"] == "d-welcome123"
        mock_client.send.assert_called_once()
        msg = mock_client.send.call_args[0][0]
        assert msg.template_id.get() == "d-welcome123"

    def test_skips_when_no_template(self):
        svc = SendGridService(
            settings=_make_settings(sendgrid_welcome_template_id=None)
        )
        result = svc.send_welcome_email(email="user@test.com")
        assert result["status"] == "skipped"

    def test_without_user_name(self):
        svc = SendGridService(settings=_make_settings())

        with patch("app.services.sendgrid_service.SendGridAPIClient") as MockSG:
            mock_client = MagicMock()
            MockSG.return_value = mock_client
            mock_client.send.return_value = _mock_response(202)

            result = svc.send_welcome_email(email="user@test.com")

        assert result["status"] == "sent"
        mock_client.send.assert_called_once()


# -------------------------------------------------------------------
# send_password_reset_email
# -------------------------------------------------------------------


class TestSendPasswordResetEmail:
    def test_success(self):
        svc = SendGridService(settings=_make_settings())

        with patch("app.services.sendgrid_service.SendGridAPIClient") as MockSG:
            mock_client = MagicMock()
            MockSG.return_value = mock_client
            mock_client.send.return_value = _mock_response(202)

            result = svc.send_password_reset_email(
                email="user@test.com",
                reset_link="https://app.test.com/reset?token=abc",
                user_name="Alex",
            )

        assert result["status"] == "sent"
        assert result["template_id"] == "d-reset456"

    def test_raises_when_no_template(self):
        svc = SendGridService(
            settings=_make_settings(sendgrid_reset_template_id=None)
        )
        with pytest.raises(SendGridError, match="Reset template ID not configured"):
            svc.send_password_reset_email(
                email="user@test.com", reset_link="https://x"
            )


# -------------------------------------------------------------------
# send_payment_confirmation_email
# -------------------------------------------------------------------


class TestSendPaymentConfirmationEmail:
    def test_success_with_amount(self):
        svc = SendGridService(settings=_make_settings())

        with patch("app.services.sendgrid_service.SendGridAPIClient") as MockSG:
            mock_client = MagicMock()
            MockSG.return_value = mock_client
            mock_client.send.return_value = _mock_response(202)

            result = svc.send_payment_confirmation_email(
                email="user@test.com",
                user_name="Alex",
                product_name="Plano Anual",
                amount=38200,
            )

        assert result["status"] == "sent"

    def test_skips_when_no_template(self):
        svc = SendGridService(
            settings=_make_settings(sendgrid_payment_confirmation_template_id=None)
        )
        result = svc.send_payment_confirmation_email(email="user@test.com")
        assert result["status"] == "skipped"


# -------------------------------------------------------------------
# send_login_code_email
# -------------------------------------------------------------------


class TestSendLoginCodeEmail:
    def test_success(self):
        svc = SendGridService(settings=_make_settings())

        with patch("app.services.sendgrid_service.SendGridAPIClient") as MockSG:
            mock_client = MagicMock()
            MockSG.return_value = mock_client
            mock_client.send.return_value = _mock_response(202)

            result = svc.send_login_code_email(email="user@test.com", code="12345")

        assert result["status"] == "sent"

    def test_raises_when_no_template(self):
        svc = SendGridService(
            settings=_make_settings(sendgrid_login_code_template_id=None)
        )
        with pytest.raises(SendGridError, match="Login code template ID"):
            svc.send_login_code_email(email="user@test.com", code="12345")


# -------------------------------------------------------------------
# send_device_alert_email
# -------------------------------------------------------------------


class TestSendDeviceAlertEmail:
    def test_success(self):
        svc = SendGridService(settings=_make_settings())

        with patch("app.services.sendgrid_service.SendGridAPIClient") as MockSG:
            mock_client = MagicMock()
            MockSG.return_value = mock_client
            mock_client.send.return_value = _mock_response(202)

            result = svc.send_device_alert_email(
                email="user@test.com",
                device_name="Chrome - Windows",
                user_name="Alex",
            )

        assert result["status"] == "sent"

    def test_skips_when_no_template(self):
        svc = SendGridService(
            settings=_make_settings(sendgrid_device_alert_template_id=None)
        )
        result = svc.send_device_alert_email(
            email="user@test.com", device_name="Chrome"
        )
        assert result["status"] == "skipped"


# -------------------------------------------------------------------
# send_login_code_whatsapp
# -------------------------------------------------------------------


class TestSendLoginCodeWhatsapp:
    def test_success(self):
        svc = SendGridService(settings=_make_settings())

        with patch("app.services.sendgrid_service.SendGridAPIClient") as MockSG:
            mock_client = MagicMock()
            MockSG.return_value = mock_client
            mock_client.send.return_value = _mock_response(202)

            result = svc.send_login_code_whatsapp(
                phone="+5511988887777", code="54321"
            )

        assert result["status"] == "sent"
        assert result["method"] == "whatsapp"

    def test_skips_when_no_whatsapp_from(self):
        svc = SendGridService(
            settings=_make_settings(sendgrid_whatsapp_from=None)
        )
        result = svc.send_login_code_whatsapp(phone="+5511988887777", code="54321")
        assert result["status"] == "skipped"


# -------------------------------------------------------------------
# Retry behavior (_send_email)
# -------------------------------------------------------------------


class TestRetryBehavior:
    def test_retry_on_5xx_then_success(self):
        svc = SendGridService(settings=_make_settings())

        call_count = 0

        def send_side_effect(_msg):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return _mock_response(500)
            return _mock_response(202)

        with patch("app.services.sendgrid_service.SendGridAPIClient") as MockSG:
            mock_client = MagicMock()
            MockSG.return_value = mock_client
            mock_client.send.side_effect = send_side_effect

            result = svc.send_welcome_email(email="retry@test.com", user_name="Test")

        assert result["status"] == "sent"
        assert call_count == 2

    def test_exhausted_retries_raises_transient(self):
        svc = SendGridService(settings=_make_settings())

        with patch("app.services.sendgrid_service.SendGridAPIClient") as MockSG:
            mock_client = MagicMock()
            MockSG.return_value = mock_client
            mock_client.send.return_value = _mock_response(503)

            with pytest.raises(SendGridTransientError):
                svc.send_welcome_email(email="fail@test.com")

        # 3 attempts total
        assert mock_client.send.call_count == 3

    def test_4xx_does_not_retry(self):
        svc = SendGridService(settings=_make_settings())

        with patch("app.services.sendgrid_service.SendGridAPIClient") as MockSG:
            mock_client = MagicMock()
            MockSG.return_value = mock_client
            mock_client.send.return_value = _mock_response(400)

            with pytest.raises(SendGridError):
                svc.send_welcome_email(email="bad@test.com")

        # Only 1 attempt — no retries on 4xx
        assert mock_client.send.call_count == 1

    def test_connection_error_retries(self):
        svc = SendGridService(settings=_make_settings())

        call_count = 0

        def send_side_effect(_msg):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ConnectionError("connection refused")
            return _mock_response(202)

        with patch("app.services.sendgrid_service.SendGridAPIClient") as MockSG:
            mock_client = MagicMock()
            MockSG.return_value = mock_client
            mock_client.send.side_effect = send_side_effect

            result = svc.send_welcome_email(
                email="timeout@test.com", user_name="Test"
            )

        assert result["status"] == "sent"
        assert call_count == 2
