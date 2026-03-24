from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProductPayload(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    name: str = Field(min_length=1)
    slug: str = Field(min_length=1, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    description: str = Field(min_length=1)
    image_url: str = Field(default="")
    image_file_name: str | None = None
    image_base64: str | None = None
    price_cash_cents: int = Field(gt=0)
    price_installment_total_cents: int = Field(gt=0)
    installments: int = Field(ge=1)
    payment_methods: list[str] = Field(min_length=1)
    status: Literal["active", "inactive"] = "active"


class ProductResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: str
    name: str
    slug: str
    description: str
    image_url: str
    price_cash_cents: int
    price_installment_total_cents: int
    installments: int
    payment_methods: list[str]
    status: str
    created_at: str
    updated_at: str
    created_by: str


class ProductsListResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    products: list[ProductResponse]
    pagination: dict
