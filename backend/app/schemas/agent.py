from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class AdminAgentPayload(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    type: str = Field(min_length=1)
    markets: list[str] = Field(min_length=1)
    status: str = Field(min_length=1)
    runtime_endpoint: str = Field(min_length=1)
    app_name: str | None = None
    interaction_mode: Literal["conversation", "action"] = "conversation"
    transport_mode: Literal["request_response", "stream"] = "request_response"
    result_mode: Literal["markdown", "structured_json"] = "markdown"
    renderer_key: str | None = None
    supports_session: bool = False
    input_schema: dict[str, Any] | None = None
    config: dict[str, Any] = Field(default_factory=dict)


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
