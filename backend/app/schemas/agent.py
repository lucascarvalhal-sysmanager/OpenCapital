from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class AdminAgentPayload(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    name: str = Field(min_length=1)
    slug: str = Field(min_length=1, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    tagline: str = Field(min_length=1)
    description: str = Field(min_length=1)
    features: list[str] = Field(default_factory=list)
    cta_text: str = Field(default="Iniciar conversa")
    icon: str = Field(default="bot")
    color: str = Field(default="primary")
    status: Literal["active", "inactive"] = "active"
    runtime_endpoint: str = Field(default="")


class AgentResult(BaseModel):
    kind: Literal["markdown", "structured_json"]
    renderer_key: str | None = None
    data: Any = None


class AgentError(BaseModel):
    code: str
    detail: str


class AgentEnvelope(BaseModel):
    agent_id: str
    interaction_mode: Literal["conversation", "action"]
    transport_mode: Literal["request_response", "stream"]
    session_id: str | None = None
    result: AgentResult | None = None
    error: AgentError | None = None


class AgentInvokePayload(BaseModel):
    input: str = Field(default="ping", min_length=1)
    session_id: str | None = None
    metadata: dict[str, Any] | None = None


class AgentFeedbackPayload(BaseModel):
    recommendation_id: str = Field(min_length=1)
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=500)


class AgentSessionPayload(BaseModel):
    state: dict[str, Any] = Field(default_factory=dict)
    conversation_purpose: str | None = Field(default=None, max_length=120)


class AgentSessionTitlePayload(BaseModel):
    user_message: str = Field(min_length=1, max_length=500)
    agent_response: str = Field(min_length=1, max_length=500)


class AgentFlowRunPayload(BaseModel):
    input: str = Field(default="ping", min_length=1)
    image_base64: str | None = None


class FlowFeedbackPayload(BaseModel):
    outcome: Literal["hit", "miss"]
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=500)
