"""Payment provider adapter — ABC for payment gateways.

Adapter pattern allows swapping between Pagar.me (active) and Stripe (dead code)
via PAYMENT_PROVIDER config. Both implementations share this interface.
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class PaymentProvider(ABC):
    """Abstract base class for payment gateway adapters."""

    @abstractmethod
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
        """Create a payment order. Returns order data with provider-specific fields."""

    @abstractmethod
    def get_order(self, order_id: str) -> dict | None:
        """Get order by ID."""

    @abstractmethod
    def process_webhook_event(self, payload: bytes, signature: str, request_id: str) -> dict:
        """Validate and process a webhook event from the payment provider."""

    @abstractmethod
    def register_user(self, data) -> dict:
        """Register user during checkout flow."""

    @abstractmethod
    def update_user_profile(self, uid: str, data) -> dict:
        """Update user profile."""

    @abstractmethod
    def get_user_profile(self, email: str) -> dict:
        """Get user profile by email."""
