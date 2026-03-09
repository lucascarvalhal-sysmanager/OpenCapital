"""Flow handler for image-analysis agent.

Steps:
1. Validate that image data is present
2. Call remote agent with image + user prompt
3. Return structured or markdown result
"""
from __future__ import annotations

from app.services.agent_flows.base import FlowContext, FlowResult
from app.services.agent_flows.runtime_caller import call_runtime


async def run(ctx: FlowContext) -> FlowResult:
    """Execute the image-analysis flow."""
    raw = await call_runtime(ctx)

    return FlowResult(
        kind=raw.get("kind", "markdown"),
        data=raw.get("data"),
        renderer_key=raw.get("renderer_key"),
        session_id=raw.get("session_id"),
    )
