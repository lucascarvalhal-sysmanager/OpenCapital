"""Factory to build the active payment provider based on config.

Usage:
    from app.services.payment_factory import get_payment_service
    service = get_payment_service()
"""
from __future__ import annotations

from app.core.config import get_settings
from app.services.payment_provider import PaymentProvider


def get_payment_service(**kwargs) -> PaymentProvider:
    """Return the configured payment provider instance.

    PAYMENT_PROVIDER=pagarme (default, active)
    PAYMENT_PROVIDER=stripe  (dead code, kept for future use)
    """
    settings = kwargs.pop("settings", None) or get_settings()
    provider = settings.payment_provider

    if provider == "stripe":
        from app.services.stripe_service import StripePaymentService
        return StripePaymentService(settings=settings, **kwargs)

    # Default: Pagar.me (active gateway)
    from app.services.pagarme_service import PagarmePaymentService
    return PagarmePaymentService(settings=settings, **kwargs)
