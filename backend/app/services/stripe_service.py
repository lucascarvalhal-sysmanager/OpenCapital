from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import stripe
import structlog
from firebase_admin import auth, firestore

from app.core.config import Settings, get_settings
from app.core.firebase import get_firebase_app
from app.schemas.checkout import CheckoutUserRegistration, CheckoutUserUpdate
from app.services.auth_service import (
    SendGridEmailSender,
    StubEmailSender,
    _build_email_sender,
)
from app.services.sendgrid_service import SendGridService

logger = structlog.get_logger("stripe_service")

PRICE_CASH_CENTS = 195000
PRICE_INSTALLMENT_TOTAL_CENTS = 234000


class StripePaymentService:
    def __init__(
        self,
        *,
        settings: Settings | None = None,
        auth_client=None,
        db_client=None,
        email_sender: StubEmailSender | SendGridEmailSender | None = None,
        sendgrid_service: SendGridService | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.auth_client = auth_client or auth
        self.db = db_client or firestore.client(app=get_firebase_app())
        self.email_sender = email_sender or _build_email_sender(self.settings)
        self._sg = sendgrid_service or SendGridService(settings=self.settings)
        stripe.api_key = self.settings.stripe_secret_key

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
        self.db.collection("users").document(uid).set({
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

    def create_payment_intent(
        self,
        *,
        user_uid: str,
        product_slug: str,
        payment_method: str,
        installments: int,
        xpromo: str | None,
    ) -> dict:
        if payment_method == "card" and installments == 12:
            amount_cents = PRICE_INSTALLMENT_TOTAL_CENTS
        else:
            amount_cents = PRICE_CASH_CENTS

        intent_params: dict = {
            "amount": amount_cents,
            "currency": "brl",
            "payment_method_types": [payment_method],
            "metadata": {"user_uid": user_uid, "product_slug": product_slug},
        }

        if payment_method == "card" and installments == 12:
            intent_params["payment_method_options"] = {
                "card": {"installments": {"enabled": True}},
            }

        payment_intent = stripe.PaymentIntent.create(**intent_params)

        order_id = str(uuid.uuid4())
        self.db.collection("orders").document(order_id).set({
            "order_id": order_id,
            "user_uid": user_uid,
            "product_slug": product_slug,
            "amount_cents": amount_cents,
            "payment_method": payment_method,
            "installments": installments,
            "status": "pending",
            "stripe_payment_intent_id": payment_intent.id,
            "xpromo": xpromo,
            "created_at": datetime.now(UTC).isoformat(),
            "updated_at": datetime.now(UTC).isoformat(),
            "paid_at": None,
        })

        return {
            "client_secret": payment_intent.client_secret,
            "payment_intent_id": payment_intent.id,
            "amount_cents": amount_cents,
            "payment_method": payment_method,
            "order_id": order_id,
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

    def process_webhook_event(self, event: stripe.Event, request_id: str) -> dict:
        event_id = event.id

        if self._try_mark_event_processing(event_id):
            return {"event_id": event_id, "status": "duplicate", "duplicate": True}

        event_type = event.type
        status = "ignored"

        if event_type == "payment_intent.succeeded":
            self._handle_payment_succeeded(event)
            status = "processed"
        elif event_type == "payment_intent.payment_failed":
            self._handle_payment_failed(event)
            status = "processed"
        elif event_type == "charge.refunded":
            self._handle_charge_refunded(event)
            status = "processed"

        self._mark_event_done(event_id=event_id, event_type=event_type, request_id=request_id, status=status)
        return {"event_id": event_id, "event_type": event_type, "status": status, "duplicate": False}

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

    def _find_order_by_payment_intent(self, payment_intent_id: str) -> tuple[str, dict] | None:
        query = (
            self.db.collection("orders")
            .where("stripe_payment_intent_id", "==", payment_intent_id)
            .limit(1)
            .get()
        )
        for doc in query:
            return doc.id, doc.to_dict()
        return None

    def _handle_payment_succeeded(self, event: stripe.Event) -> None:
        payment_intent = event.data.object
        payment_intent_id = payment_intent.id
        user_uid = payment_intent.metadata.get("user_uid")

        # Extract actual installments from Stripe's charge data
        actual_installments = 1
        actual_amount = getattr(payment_intent, "amount", None)
        charges = getattr(payment_intent, "charges", None) or getattr(payment_intent, "latest_charge", None)
        try:
            charge_list = getattr(charges, "data", None) if charges else None
            if charge_list:
                charge = charge_list[0]
                plan = getattr(charge, "payment_method_details", {})
                card_details = getattr(plan, "card", None) or (plan.get("card") if isinstance(plan, dict) else None)
                if card_details:
                    installments_info = (
                            getattr(card_details, "installments", None)
                            or (card_details.get("installments") if isinstance(card_details, dict) else None)
                        )
                    if installments_info:
                        count = (
                            getattr(installments_info, "count", None)
                            or (installments_info.get("count") if isinstance(installments_info, dict) else None)
                        )
                        if count:
                            actual_installments = count
        except Exception:
            pass  # best-effort — keep what we have in the order

        result = self._find_order_by_payment_intent(payment_intent_id)
        if result:
            doc_id, order_data = result
            update_data: dict = {
                "status": "paid",
                "paid_at": datetime.now(UTC).isoformat(),
                "updated_at": datetime.now(UTC).isoformat(),
            }
            if actual_installments > 1:
                update_data["installments"] = actual_installments
            if actual_amount:
                update_data["amount_cents"] = actual_amount
            self.db.collection("orders").document(doc_id).update(update_data)
            user_email = order_data.get("user_email")
        else:
            user_email = None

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

            # Send emails (graceful degradation — failures don't block)
            resolved_email = user_email
            user_display_name = None
            try:
                user = self.auth_client.get_user(user_uid)
                resolved_email = getattr(user, "email", user_email) or user_email
                user_display_name = getattr(user, "display_name", None)
            except Exception:
                logger.warning("user_lookup_for_email_failed", user_uid=user_uid)

            if resolved_email:
                try:
                    self.email_sender.send_initial_credentials(
                        email=resolved_email, temporary_password="", request_id=event.id,
                    )
                    logger.info("welcome_email_sent", email=resolved_email, event_id=event.id)
                except Exception:
                    logger.error("welcome_email_failed", user_uid=user_uid, event_id=event.id, exc_info=True)

                try:
                    self._sg.send_payment_confirmation_email(
                        email=resolved_email,
                        user_name=user_display_name,
                        amount=getattr(payment_intent, "amount", None),
                    )
                    logger.info("payment_confirmation_email_sent", email=resolved_email, event_id=event.id)
                except Exception:
                    logger.error(
                        "payment_confirmation_email_failed",
                        user_uid=user_uid, event_id=event.id, exc_info=True,
                    )

    def _handle_payment_failed(self, event: stripe.Event) -> None:
        payment_intent = event.data.object
        result = self._find_order_by_payment_intent(payment_intent.id)
        if result:
            doc_id, _ = result
            self.db.collection("orders").document(doc_id).update({
                "status": "failed",
                "updated_at": datetime.now(UTC).isoformat(),
            })

    def _handle_charge_refunded(self, event: stripe.Event) -> None:
        charge = event.data.object
        payment_intent_id = charge.payment_intent

        result = self._find_order_by_payment_intent(payment_intent_id)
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
