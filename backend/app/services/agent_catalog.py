from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AgentModule:
    slug: str
    title: str
    description: str
    route: str
    config_key: str
    backend_flow: str


_AGENT_CATALOG: tuple[AgentModule, ...] = (
    AgentModule(
        slug="trade-analyzer",
        title="Analista de Trades",
        description="Analisa oportunidades de trade com base em dados de mercado e retorna recomendacoes estruturadas.",
        route="/agents/trade-analyzer",
        config_key="trade_analyzer_endpoint",
        backend_flow="trade_analyzer",
    ),
    AgentModule(
        slug="news-digest",
        title="Resumo de Noticias",
        description="Consolida noticias relevantes do mercado financeiro em resumos objetivos.",
        route="/agents/news-digest",
        config_key="news_digest_endpoint",
        backend_flow="news_digest",
    ),
    AgentModule(
        slug="portfolio-advisor",
        title="Consultor de Carteira",
        description="Orienta decisoes de alocacao e balanceamento da carteira de investimentos.",
        route="/agents/portfolio-advisor",
        config_key="portfolio_advisor_endpoint",
        backend_flow="portfolio_advisor",
    ),
    AgentModule(
        slug="market-pulse",
        title="Pulso do Mercado",
        description="Panorama geral do mercado com indicadores-chave e tendencias do dia.",
        route="/agents/market-pulse",
        config_key="market_pulse_endpoint",
        backend_flow="market_pulse",
    ),
)

_SLUG_INDEX: dict[str, AgentModule] = {m.slug: m for m in _AGENT_CATALOG}
_CONFIG_KEY_INDEX: dict[str, AgentModule] = {m.config_key: m for m in _AGENT_CATALOG}


def get_all_modules() -> tuple[AgentModule, ...]:
    return _AGENT_CATALOG


def get_module_by_slug(slug: str) -> AgentModule | None:
    return _SLUG_INDEX.get(slug)


def get_module_by_config_key(config_key: str) -> AgentModule | None:
    return _CONFIG_KEY_INDEX.get(config_key)


def is_slug_supported(slug: str) -> bool:
    return slug in _SLUG_INDEX


def resolve_flow(slug: str) -> str | None:
    module = _SLUG_INDEX.get(slug)
    return module.backend_flow if module else None


def require_supported_slug(slug: str) -> AgentModule:
    module = _SLUG_INDEX.get(slug)
    if module is None:
        raise ValueError(f"Slug nao suportado: {slug}")
    return module


def is_module_available(slug: str, configured_keys: dict[str, str | None]) -> bool:
    module = _SLUG_INDEX.get(slug)
    if module is None:
        return False
    value = configured_keys.get(module.config_key)
    return isinstance(value, str) and len(value.strip()) > 0
