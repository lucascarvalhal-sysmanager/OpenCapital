from __future__ import annotations

from app.services.agent_flows.catalog import get_flow_handler, get_supported_slugs, is_supported_slug


def test_supported_slugs_returns_known_agents() -> None:
    slugs = get_supported_slugs()
    assert "image-analysis" in slugs
    assert "portfolio" in slugs
    assert "news" in slugs


def test_is_supported_slug_true_for_known() -> None:
    assert is_supported_slug("image-analysis") is True
    assert is_supported_slug("portfolio") is True
    assert is_supported_slug("news") is True


def test_is_supported_slug_false_for_unknown() -> None:
    assert is_supported_slug("unknown-agent") is False
    assert is_supported_slug("") is False


def test_get_flow_handler_returns_callable() -> None:
    handler = get_flow_handler("image-analysis")
    assert handler is not None
    assert callable(handler)


def test_get_flow_handler_returns_none_for_unknown() -> None:
    handler = get_flow_handler("unknown")
    assert handler is None
