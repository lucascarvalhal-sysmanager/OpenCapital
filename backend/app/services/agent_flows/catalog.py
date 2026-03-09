"""Flow catalog: maps agent slugs to their flow handlers.

Each supported agent slug has a corresponding flow handler that orchestrates
the full lifecycle: validate input, resolve endpoint, call remote agent,
and post-process the result.

Only slugs registered here can be executed. Unknown slugs return 404.
"""
from __future__ import annotations

from typing import Any

from app.services.agent_flows.base import FlowContext, FlowResult
from app.services.agent_flows.handlers import image_analysis, news, portfolio, print_and_trade

# slug -> flow handler function
_FLOW_REGISTRY: dict[str, Any] = {
    "image-analysis": image_analysis.run,
    "portfolio": portfolio.run,
    "news": news.run,
    "print-and-trade": print_and_trade.run,
}


def get_flow_handler(slug: str):
    """Return the flow handler for the given slug, or None if unsupported."""
    return _FLOW_REGISTRY.get(slug)


def get_supported_slugs() -> list[str]:
    """Return list of all slugs supported by code."""
    return sorted(_FLOW_REGISTRY.keys())


def is_supported_slug(slug: str) -> bool:
    """Check if a slug has a corresponding flow handler."""
    return slug in _FLOW_REGISTRY


__all__ = [
    "FlowContext",
    "FlowResult",
    "get_flow_handler",
    "get_supported_slugs",
    "is_supported_slug",
]
