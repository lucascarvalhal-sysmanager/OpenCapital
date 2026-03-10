from __future__ import annotations

from pydantic import BaseModel, Field


class UpdateRolePayload(BaseModel):
    role: str = Field(..., description="Nova role do usuario")


class UpdateStatusPayload(BaseModel):
    is_active: bool = Field(..., description="Ativar ou desativar usuario")
