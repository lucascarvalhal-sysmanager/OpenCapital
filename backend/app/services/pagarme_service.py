"""Pagar.me payment service — active gateway.

Uses Pagar.me Orders API v5 for:
- Pix (a vista)
- Credit card a vista com desconto
- Credit card parcelado ate 12x

Webhooks: order.paid, order.canceled, charge.refunded
Signature validation: HMAC-SHA256
"""
from __future__ import annotations

import hashlib
import hmac
import json
import uuid
from datetime import UTC, datetime, timedelta

import httpx
import structlog
from firebase_admin import auth, firestore

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app
from app.schemas.checkout import CheckoutUserRegistration, CheckoutUserUpdate
from app.services.auth_service import (
    SendGridEmailSender,
    StubEmailSender,
    _build_email_sender,
)
from app.services.payment_provider import PaymentProvider
from app.services.sendgrid_service import SendGridService

logger = structlog.get_logger("pagarme_service")

PAGARME_API_URL = "https://api.pagar.me/core/v5/"


_ERROR_MAP: dict[str, str] = {
    "billing": "Erro no endereco de cobranca. Verifique seu cadastro.",
    "invalid cpf": "CPF invalido. Verifique seus dados.",
    "card_token": "Dados do cartao invalidos. Tente novamente.",
    "expired": "Cartao expirado. Use outro cartao.",
    "insufficient": "Saldo insuficiente. Tente outro cartao ou forma de pagamento.",
    "declined": "Pagamento recusado pela operadora. Tente outro cartao.",
    "not_permitted": "Transacao nao permitida pela operadora.",
    "action_forbidden": "Forma de pagamento nao disponivel no momento.",
    "antifraud": "Pagamento recusado pela analise de seguranca.",
}


def _friendly_error(raw: str) -> str:
    """Map Pagar.me raw error to user-friendly Portuguese message."""
    lower = raw.lower()
    for key, msg in _ERROR_MAP.items():
        if key in lower:
            return msg
    return "Nao foi possivel processar o pagamento. Tente novamente ou use outra forma de pagamento."


class PaymentError(AppException):
    """Raised when Pagar.me rejects a payment."""
    def __init__(self, detail: str) -> None:
        friendly = _friendly_error(detail)
        super().__init__(code="PAYMENT_FAILED", detail=friendly, status_code=422)

PRICE_CASH_CENTS = 195000  # R$ 1.950 — Pix ou cartao a vista (1x)
PRICE_INSTALLMENT_TOTAL_CENTS = 234000  # R$ 2.340 — cartao parcelado (12x R$ 195)


class PagarmePaymentService(PaymentProvider):
    def __init__(
        self,
        *,
        settings: Settings | None = None,
        auth_client=None,
        db_client=None,
        email_sender: StubEmailSender | SendGridEmailSender | None = None,
        sendgrid_service: SendGridService | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.auth_client = auth_client or auth
        self.db = db_client or firestore.client(app=get_firebase_app())
        self.email_sender = email_sender or _build_email_sender(self.settings)
        self._sg = sendgrid_service or SendGridService(settings=self.settings)
        self._api_key = self.settings.pagarme_api_key or ""
        self._http = http_client or httpx.Client(
            base_url=PAGARME_API_URL,
            auth=(self._api_key, ""),
            headers={"Content-Type": "application/json"},
            timeout=30.0,
        )

    # ���─ User management (shared with Stripe — same Firestore/Firebase logic) ──

    def register_user(self, data: CheckoutUserRegistration) -> dict:
        user = self.auth_client.create_user(
            email=data.email,
            display_name=data.name,
            password=data.password,
        )

        self.auth_client.set_custom_user_claims(user.uid, {
            "role": "trader",
            "subscription": "pending",
        })

        self.db.collection("users").document(user.uid).set({
            "uid": user.uid,
            "email": data.email,
            "user_name": data.name,
            "birth_date": data.birth_date,
            "cpf": data.cpf,
            "phone": data.phone,
            "subscription_status": "pending",
            "accepts_notifications": data.accepts_notifications,
            "address": {
                "cep": data.cep,
                "street": data.street,
                "number": data.number,
                "complement": data.complement,
                "neighborhood": data.neighborhood,
                "city": data.city,
                "state": data.state,
            },
            "created_at": datetime.now(UTC).isoformat(),
            "updated_at": datetime.now(UTC).isoformat(),
        })

        return {"uid": user.uid, "email": data.email}

    def update_user_profile(self, uid: str, data: CheckoutUserUpdate) -> dict:
        # Get email from Firebase Auth to persist in Firestore
        try:
            fb_user = self.auth_client.get_user(uid)
            email = fb_user.email or ""
        except Exception:
            email = ""

        self.db.collection("users").document(uid).set({
            "email": email,
            "user_name": data.name,
            "birth_date": data.birth_date,
            "cpf": data.cpf,
            "phone": data.phone,
            "accepts_notifications": data.accepts_notifications,
            "address": {
                "cep": data.cep,
                "street": data.street,
                "number": data.number,
                "complement": data.complement,
                "neighborhood": data.neighborhood,
                "city": data.city,
                "state": data.state,
            },
            "updated_at": datetime.now(UTC).isoformat(),
        }, merge=True)

        return {"uid": uid}

    def get_user_profile(self, email: str) -> dict:
        user = self.auth_client.get_user_by_email(email)
        doc = self.db.collection("users").document(user.uid).get()
        if not doc.exists:
            return {"uid": user.uid, "email": email}
        user_data = doc.to_dict()
        return {
            "uid": user.uid,
            "email": email,
            "name": user_data.get("user_name"),
            "address": user_data.get("address"),
            "cpf": user_data.get("cpf"),
            "phone": user_data.get("phone"),
            "birth_date": user_data.get("birth_date"),
        }

    # ── Payment ──

    def _resolve_amount(self, payment_method: str, installments: int) -> int:
        if installments > 1:
            return PRICE_INSTALLMENT_TOTAL_CENTS
        return PRICE_CASH_CENTS  # Pix ou cartao a vista — mesmo preco

    def create_order(
        self,
        *,
        user_uid: str,
        product_slug: str,
        payment_method: str,
        installments: int,
        card_hash: str | None = None,
        xpromo: str | None = None,
    ) -> dict:
        amount_cents = self._resolve_amount(payment_method, installments)
        order_id = str(uuid.uuid4())

        # Fetch user data for Pagar.me customer
        user_doc = self.db.collection("users").document(user_uid).get()
        user_data = user_doc.to_dict() if user_doc.exists else {}
        address = user_data.get("address", {})

        # Fallback: get email from Firebase Auth if not in Firestore
        if not user_data.get("email"):
            try:
                fb_user = self.auth_client.get_user(user_uid)
                user_data["email"] = fb_user.email or ""
            except Exception:
                pass

        billing_address = {
            "country": "BR",
            "state": address.get("state", ""),
            "city": address.get("city", ""),
            "neighborhood": address.get("neighborhood", ""),
            "street": address.get("street", ""),
            "street_number": address.get("number", ""),
            "complement": address.get("complement", "") or "",
            "zip_code": address.get("cep", ""),
            "line_1": f"{address.get('number', 'SN')}, {address.get('street', '')}, {address.get('neighborhood', '')}",
            "line_2": address.get("complement", "") or "",
        }

        customer: dict = {
            "name": user_data.get("user_name", ""),
            "email": user_data.get("email", ""),
            "type": "individual",
            "document": user_data.get("cpf", ""),
            "document_type": "CPF",
            "phones": {
                "mobile_phone": {
                    "country_code": "55",
                    "area_code": (user_data.get("phone", "") or "")[:2],
                    "number": (user_data.get("phone", "") or "")[2:],
                },
            },
            "address": billing_address,
        }

        # Build Pagar.me order payload
        pagarme_payload: dict = {
            "customer": customer,
            "items": [
                {
                    "amount": amount_cents,
                    "description": product_slug,
                    "quantity": 1,
                    "code": product_slug,
                }
            ],
            "payments": [
                self._build_payment_payload(
                    payment_method, amount_cents, installments,
                    card_hash, billing_address,
                ),
            ],
            "metadata": {
                "user_uid": user_uid,
                "product_slug": product_slug,
                "internal_order_id": order_id,
            },
        }

        logger.info("pagarme_order_payload", payments=pagarme_payload.get("payments"))
        response = self._http.post("orders", json=pagarme_payload)
        pagarme_order = response.json()

        # Handle API-level errors (4xx)
        if response.status_code >= 400:
            error_msg = pagarme_order.get("message", "Erro ao processar pagamento")
            error_details = pagarme_order.get("errors", {})
            logger.error(
            "pagarme_api_error",
            status=response.status_code,
            body=error_msg,
            errors=error_details,
            customer=customer,
        )
            raise PaymentError(error_msg)

        # Handle gateway-level errors (order created but charge failed)
        charges = pagarme_order.get("charges", [])
        gateway_errors = None
        if charges:
            lt = charges[0].get("last_transaction", {})
            gw = lt.get("gateway_response", {})
            gateway_errors = gw.get("errors")
            if pagarme_order.get("status") == "failed" and gateway_errors:
                error_msg = gateway_errors[0].get("message", "Pagamento recusado")
                logger.error("pagarme_gateway_error", order_id=order_id, errors=gateway_errors)
                raise PaymentError(error_msg)

        logger.info(
            "pagarme_order_response",
            order_id=order_id,
            pagarme_status=pagarme_order.get("status"),
            charges_count=len(charges),
        )

        # Extract Pix data if applicable
        pix_data = self._extract_pix_data(pagarme_order) if payment_method == "pix" else {}
        if payment_method == "pix":
            logger.info("pix_data_extracted", pix_data=pix_data)

        # Persist order in Firestore
        self.db.collection("orders").document(order_id).set({
            "order_id": order_id,
            "user_uid": user_uid,
            "product_slug": product_slug,
            "amount_cents": amount_cents,
            "payment_method": payment_method,
            "installments": installments,
            "status": "pending",
            "pagarme_order_id": pagarme_order.get("id"),
            "xpromo": xpromo,
            "created_at": datetime.now(UTC).isoformat(),
            "updated_at": datetime.now(UTC).isoformat(),
            "paid_at": None,
        })

        return {
            "order_id": order_id,
            "status": "pending",
            "amount_cents": amount_cents,
            "payment_method": payment_method,
            "installments": installments,
            **pix_data,
        }

    def _build_payment_payload(
        self,
        payment_method: str,
        amount_cents: int,
        installments: int,
        card_token: str | None,
        billing_address: dict | None = None,
    ) -> dict:
        if payment_method == "pix":
            return {
                "payment_method": "pix",
                "pix": {
                    "expires_in": 1800,  # 30 minutes
                },
                "amount": amount_cents,
            }

        # credit_card — card_token is a Pagar.me token ID (from POST /tokens)
        # Card data was tokenized client-side, never touches our backend (PCI compliant)
        # Note: billing_address is NOT tokenized, so it must be sent inside a "card" object
        # alongside the card_token (per Pagar.me v5 docs)
        cc_billing = {
            "line_1": billing_address.get("line_1", ""),
            "line_2": billing_address.get("line_2", ""),
            "zip_code": billing_address.get("zip_code", ""),
            "city": billing_address.get("city", ""),
            "state": billing_address.get("state", ""),
            "country": "BR",
        } if billing_address else {}

        payment: dict = {
            "payment_method": "credit_card",
            "credit_card": {
                "installments": installments,
                "card_token": card_token,
                "card": {
                    "billing_address": cc_billing,
                },
                "statement_descriptor": "OPENCAPITAL",
            },
            "amount": amount_cents,
        }
        return payment

    def _extract_pix_data(self, pagarme_order: dict) -> dict:
        charges = pagarme_order.get("charges", [])
        if not charges:
            return {}
        last_transaction = charges[0].get("last_transaction", {})
        return {
            "pix_qr_code": last_transaction.get("qr_code"),
            "pix_qr_code_url": last_transaction.get("qr_code_url"),
            "pix_expires_at": last_transaction.get("expires_at"),
        }

    def get_order(self, order_id: str) -> dict | None:
        doc = self.db.collection("orders").document(order_id).get()
        if not doc.exists:
            return None
        data = doc.to_dict()
        return {
            "order_id": data["order_id"],
            "status": data["status"],
            "amount_cents": data["amount_cents"],
            "payment_method": data["payment_method"],
            "installments": data["installments"],
        }

    # ── Webhooks ──

    def process_webhook_event(self, payload: bytes, signature: str, request_id: str) -> dict:
        event = json.loads(payload)
        event_id = event.get("id", str(uuid.uuid4()))
        event_type = event.get("type", "")

        if self._try_mark_event_processing(event_id):
            return {"event_id": event_id, "status": "duplicate", "duplicate": True}

        status = "ignored"

        if event_type == "order.paid":
            self._handle_order_paid(event)
            status = "processed"
        elif event_type == "order.canceled":
            self._handle_order_canceled(event)
            status = "processed"
        elif event_type == "charge.refunded":
            self._handle_charge_refunded(event)
            status = "processed"

        self._mark_event_done(event_id=event_id, event_type=event_type, request_id=request_id, status=status)
        return {"event_id": event_id, "event_type": event_type, "status": status, "duplicate": False}

    @staticmethod
    def verify_webhook_signature(payload: bytes, signature: str, api_key: str) -> bool:
        expected = hmac.new(api_key.encode(), payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)

    def _event_doc(self, event_id: str):
        return self.db.collection("webhook_events").document(event_id)

    def _try_mark_event_processing(self, event_id: str) -> bool:
        try:
            self._event_doc(event_id).create(
                {"status": "processing", "created_at": datetime.now(UTC).isoformat()}
            )
            return False
        except Exception as exc:
            if "alreadyexists" in exc.__class__.__name__.lower() or "alreadyexists" in str(exc).lower():
                return True
            raise

    def _mark_event_done(self, *, event_id: str, event_type: str, request_id: str, status: str) -> None:
        self._event_doc(event_id).set(
            {
                "status": status,
                "event_type": event_type,
                "processed_by_request_id": request_id,
                "updated_at": datetime.now(UTC).isoformat(),
            },
            merge=True,
        )

    def _find_order_by_pagarme_id(self, pagarme_order_id: str) -> tuple[str, dict] | None:
        query = (
            self.db.collection("orders")
            .where("pagarme_order_id", "==", pagarme_order_id)
            .limit(1)
            .get()
        )
        for doc in query:
            return doc.id, doc.to_dict()
        return None

    def _handle_order_paid(self, event: dict) -> None:
        data = event.get("data", {})
        pagarme_order_id = data.get("id")
        metadata = data.get("metadata", {})
        user_uid = metadata.get("user_uid")

        result = self._find_order_by_pagarme_id(pagarme_order_id)
        if result:
            doc_id, order_data = result
            self.db.collection("orders").document(doc_id).update({
                "status": "paid",
                "paid_at": datetime.now(UTC).isoformat(),
                "updated_at": datetime.now(UTC).isoformat(),
            })

        if user_uid:
            expires_at = (datetime.now(UTC) + timedelta(days=365)).isoformat()
            self.auth_client.set_custom_user_claims(user_uid, {
                "role": "trader",
                "subscription": "active",
                "subscription_expires_at": expires_at,
            })
            self.db.collection("users").document(user_uid).set({
                "subscription_status": "active",
                "subscription_expires_at": expires_at,
                "updated_at": datetime.now(UTC).isoformat(),
            }, merge=True)

            # Send emails (graceful degradation)
            resolved_email = None
            user_display_name = None
            try:
                user = self.auth_client.get_user(user_uid)
                resolved_email = getattr(user, "email", None)
                user_display_name = getattr(user, "display_name", None)
            except Exception:
                logger.warning("user_lookup_for_email_failed", user_uid=user_uid)

            if resolved_email:
                try:
                    self.email_sender.send_initial_credentials(
                        email=resolved_email, temporary_password="", request_id=event.get("id", ""),
                    )
                    logger.info("welcome_email_sent", email=resolved_email)
                except Exception:
                    logger.error("welcome_email_failed", user_uid=user_uid, exc_info=True)

                try:
                    amount = data.get("amount")
                    self._sg.send_payment_confirmation_email(
                        email=resolved_email,
                        user_name=user_display_name,
                        amount=amount,
                    )
                    logger.info("payment_confirmation_email_sent", email=resolved_email)
                except Exception:
                    logger.error("payment_confirmation_email_failed", user_uid=user_uid, exc_info=True)

    def _handle_order_canceled(self, event: dict) -> None:
        data = event.get("data", {})
        pagarme_order_id = data.get("id")

        result = self._find_order_by_pagarme_id(pagarme_order_id)
        if result:
            doc_id, _ = result
            self.db.collection("orders").document(doc_id).update({
                "status": "canceled",
                "updated_at": datetime.now(UTC).isoformat(),
            })

    def _handle_charge_refunded(self, event: dict) -> None:
        data = event.get("data", {})
        order_data_nested = data.get("order", {})
        pagarme_order_id = order_data_nested.get("id") or data.get("id")

        result = self._find_order_by_pagarme_id(pagarme_order_id)
        if result:
            doc_id, order_data = result
            self.db.collection("orders").document(doc_id).update({
                "status": "refunded",
                "updated_at": datetime.now(UTC).isoformat(),
            })

            user_uid = order_data.get("user_uid")
            if user_uid:
                self.auth_client.set_custom_user_claims(user_uid, {
                    "role": "trader",
                    "subscription": "cancelled",
                })
                self.db.collection("users").document(user_uid).set({
                    "subscription_status": "cancelled",
                    "updated_at": datetime.now(UTC).isoformat(),
                }, merge=True)
