from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class VerifyCodeRequest(BaseModel):
    code_id: str
    code: str = Field(min_length=5, max_length=5, pattern=r"^[0-9]{5}$")


class ResendCodeRequest(BaseModel):
    code_id: str
    method: Literal["email", "whatsapp"] = "email"
    phone: str | None = None
