"""Base types for agent flow handlers."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class FlowContext:
    """Input context passed to every flow handler."""

    slug: str
    runtime_endpoint: str
    user_input: str
    user_id: str
    request_id: str | None = None
    image_base64: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class FlowResult:
    """Standardized result returned by every flow handler."""

    kind: str = "markdown"
    data: Any = None
    renderer_key: str | None = None
    session_id: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)
