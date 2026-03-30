from typing import Literal

from pydantic import BaseModel, field_validator


class CheckoutUserRegistration(BaseModel):
    name: str
    birth_date: str
    cpf: str
    phone: str
    email: str
    password: str
    cep: str
    street: str
    number: str
    complement: str | None = None
    neighborhood: str
    city: str
    state: str
    accepts_terms: bool
    accepts_notifications: bool

    @field_validator("cpf")
    @classmethod
    def validate_cpf(cls, value: str) -> str:
        digits = "".join(c for c in value if c.isdigit())
        if len(digits) != 11:
            raise ValueError("CPF must have exactly 11 digits")
        return digits

    @field_validator("cep")
    @classmethod
    def validate_cep(cls, value: str) -> str:
        digits = "".join(c for c in value if c.isdigit())
        if len(digits) != 8:
            raise ValueError("CEP must have exactly 8 digits")
        return digits

    @field_validator("accepts_terms")
    @classmethod
    def validate_accepts_terms(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Terms must be accepted")
        return value


class CheckoutUserUpdate(BaseModel):
    uid: str
    name: str
    birth_date: str
    cpf: str
    phone: str
    cep: str
    street: str
    number: str
    complement: str | None = None
    neighborhood: str
    city: str
    state: str
    accepts_notifications: bool

    @field_validator("cpf")
    @classmethod
    def validate_cpf(cls, value: str) -> str:
        digits = "".join(c for c in value if c.isdigit())
        if len(digits) != 11:
            raise ValueError("CPF must have exactly 11 digits")
        return digits

    @field_validator("cep")
    @classmethod
    def validate_cep(cls, value: str) -> str:
        digits = "".join(c for c in value if c.isdigit())
        if len(digits) != 8:
            raise ValueError("CEP must have exactly 8 digits")
        return digits


class CheckoutEmailCheck(BaseModel):
    email: str


class CheckoutLoginRequest(BaseModel):
    email: str
    password: str


class CreateOrderRequest(BaseModel):
    user_uid: str
    product_slug: str
    payment_method: Literal["pix", "credit_card"]
    installments: Literal[1, 12] = 1
    card_hash: str | None = None
    xpromo: str | None = None


class CreateOrderResponse(BaseModel):
    order_id: str
    status: str
    amount_cents: int
    payment_method: str
    installments: int
    pix_qr_code: str | None = None
    pix_qr_code_url: str | None = None
    pix_expires_at: str | None = None


# Legacy — mantido para compatibilidade com stripe_service.py (codigo morto)
class CreatePaymentIntentRequest(BaseModel):
    user_uid: str
    product_slug: str
    payment_method: Literal["pix", "card"]
    installments: Literal[1, 12] = 1
    xpromo: str | None = None


class CreatePaymentIntentResponse(BaseModel):
    client_secret: str
    payment_intent_id: str
    amount_cents: int
    payment_method: str


class OrderResponse(BaseModel):
    order_id: str
    status: str
    amount_cents: int
    payment_method: str
    installments: int
