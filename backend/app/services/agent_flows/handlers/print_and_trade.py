"""Flow handler for print-and-trade agent.

Uses the ADK protocol (discover app, ensure session, POST /run) via
CloudRunAgentProvider because this runtime requires session management.

Steps:
1. Validate that image data is present
2. Call remote agent via ADK protocol with image
3. Normalize the ADK event response into a trade-card result
"""
from __future__ import annotations

import json
from typing import Any

from app.services.agent_flows.base import FlowContext, FlowResult
from app.services.agent_provider import CloudRunAgentProvider

_provider = CloudRunAgentProvider()


def _extract_structured_data(events: Any) -> dict[str, Any] | None:
    """Try to extract structured JSON from ADK event array or dict response."""
    # Already a dict with result/data
    if isinstance(events, dict):
        result = events.get("result", events)
        if isinstance(result, dict) and "data" in result:
            return result
        # Direct structured data (decision, probability, thesis)
        if "decision" in events:
            return {"kind": "structured_json", "data": events, "renderer_key": "trade_card"}
        return result

    # ADK event array — walk backwards to find last model text
    if isinstance(events, list):
        for event in reversed(events):
            if not isinstance(event, dict):
                continue
            content = event.get("content")
            if not isinstance(content, dict) or content.get("role") != "model":
                continue
            parts = content.get("parts")
            if not isinstance(parts, list):
                continue
            for part in parts:
                if not isinstance(part, dict) or part.get("thought"):
                    continue
                text = part.get("text")
                if text and isinstance(text, str):
                    text = text.strip()
                    # Try to parse as JSON
                    try:
                        parsed = json.loads(text)
                        if isinstance(parsed, dict):
                            return {
                                "kind": "structured_json",
                                "data": parsed,
                                "renderer_key": "trade_card",
                            }
                    except (json.JSONDecodeError, ValueError):
                        pass
                    # Return as markdown
                    return {"kind": "markdown", "data": text}

    return None


async def run(ctx: FlowContext) -> FlowResult:
    """Execute the print-and-trade flow via ADK protocol."""
    if not ctx.image_base64:
        return FlowResult(
            kind="markdown",
            data="Envie uma imagem do grafico para receber a recomendacao.",
        )

    metadata: dict[str, Any] = {
        "user_id": ctx.user_id,
        "image_base64": ctx.image_base64,
        "image_mime_type": "image/png",
    }

    raw = await _provider.invoke(
        runtime_endpoint=ctx.runtime_endpoint,
        user_input=ctx.user_input or "Analisar este grafico",
        metadata=metadata,
        request_id=ctx.request_id,
    )

    extracted = _extract_structured_data(raw)
    if not extracted:
        return FlowResult(kind="markdown", data=str(raw))

    return FlowResult(
        kind=extracted.get("kind", "structured_json"),
        data=extracted.get("data"),
        renderer_key=extracted.get("renderer_key", "trade_card"),
        session_id=extracted.get("session_id"),
    )
