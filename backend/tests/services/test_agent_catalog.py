from __future__ import annotations

import pytest

from app.services.agent_catalog import (
    AgentModule,
    get_all_modules,
    get_module_by_config_key,
    get_module_by_slug,
    is_module_available,
    is_slug_supported,
    require_supported_slug,
    resolve_flow,
)


class TestCatalogConsistency:
    def test_catalog_is_not_empty(self) -> None:
        modules = get_all_modules()
        assert len(modules) > 0

    def test_all_modules_have_required_fields(self) -> None:
        for m in get_all_modules():
            assert m.slug, f"Module missing slug: {m}"
            assert m.title, f"Module missing title: {m}"
            assert m.description, f"Module missing description: {m}"
            assert m.route, f"Module missing route: {m}"
            assert m.config_key, f"Module missing config_key: {m}"
            assert m.backend_flow, f"Module missing backend_flow: {m}"

    def test_slugs_are_unique(self) -> None:
        slugs = [m.slug for m in get_all_modules()]
        assert len(slugs) == len(set(slugs))

    def test_config_keys_are_unique(self) -> None:
        keys = [m.config_key for m in get_all_modules()]
        assert len(keys) == len(set(keys))

    def test_backend_flows_are_unique(self) -> None:
        flows = [m.backend_flow for m in get_all_modules()]
        assert len(flows) == len(set(flows))

    def test_routes_follow_slug_pattern(self) -> None:
        for m in get_all_modules():
            assert m.route == f"/agents/{m.slug}"

    def test_modules_are_immutable(self) -> None:
        m = get_all_modules()[0]
        with pytest.raises(AttributeError):
            m.slug = "hacked"  # type: ignore[misc]


class TestSlugLookup:
    def test_known_slug_returns_module(self) -> None:
        result = get_module_by_slug("trade-analyzer")
        assert result is not None
        assert result.slug == "trade-analyzer"

    def test_unknown_slug_returns_none(self) -> None:
        assert get_module_by_slug("does-not-exist") is None

    def test_is_slug_supported_true(self) -> None:
        assert is_slug_supported("trade-analyzer") is True

    def test_is_slug_supported_false(self) -> None:
        assert is_slug_supported("fantasy-agent") is False


class TestFlowResolution:
    def test_resolve_flow_known_slug(self) -> None:
        flow = resolve_flow("trade-analyzer")
        assert flow == "trade_analyzer"

    def test_resolve_flow_unknown_slug(self) -> None:
        assert resolve_flow("unknown") is None


class TestConfigKeyLookup:
    def test_known_config_key_returns_module(self) -> None:
        result = get_module_by_config_key("trade_analyzer_endpoint")
        assert result is not None
        assert result.slug == "trade-analyzer"

    def test_unknown_config_key_returns_none(self) -> None:
        assert get_module_by_config_key("nonexistent_endpoint") is None


class TestRequireSupportedSlug:
    def test_supported_slug_returns_module(self) -> None:
        module = require_supported_slug("trade-analyzer")
        assert module.slug == "trade-analyzer"

    def test_unsupported_slug_raises_value_error(self) -> None:
        with pytest.raises(ValueError, match="Slug nao suportado"):
            require_supported_slug("fantasy-agent")


class TestModuleAvailability:
    def test_slug_supported_key_present_returns_true(self) -> None:
        keys = {"trade_analyzer_endpoint": "https://runtime.example.com"}
        assert is_module_available("trade-analyzer", keys) is True

    def test_slug_supported_key_absent_returns_false(self) -> None:
        assert is_module_available("trade-analyzer", {}) is False

    def test_slug_supported_key_empty_returns_false(self) -> None:
        keys = {"trade_analyzer_endpoint": "   "}
        assert is_module_available("trade-analyzer", keys) is False

    def test_slug_supported_key_none_returns_false(self) -> None:
        keys: dict[str, str | None] = {"trade_analyzer_endpoint": None}
        assert is_module_available("trade-analyzer", keys) is False

    def test_unsupported_slug_returns_false(self) -> None:
        keys = {"trade_analyzer_endpoint": "https://runtime.example.com"}
        assert is_module_available("fantasy-agent", keys) is False
