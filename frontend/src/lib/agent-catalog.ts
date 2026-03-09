export type AgentModule = {
  readonly slug: string;
  readonly title: string;
  readonly description: string;
  readonly route: string;
  readonly configKey: string;
  readonly backendFlow: string;
};

const AGENT_CATALOG: readonly AgentModule[] = [
  {
    slug: "trade-analyzer",
    title: "Analista de Trades",
    description: "Analisa oportunidades de trade com base em dados de mercado e retorna recomendacoes estruturadas.",
    route: "/agents/trade-analyzer",
    configKey: "trade_analyzer_endpoint",
    backendFlow: "trade_analyzer",
  },
  {
    slug: "news-digest",
    title: "Resumo de Noticias",
    description: "Consolida noticias relevantes do mercado financeiro em resumos objetivos.",
    route: "/agents/news-digest",
    configKey: "news_digest_endpoint",
    backendFlow: "news_digest",
  },
  {
    slug: "portfolio-advisor",
    title: "Consultor de Carteira",
    description: "Orienta decisoes de alocacao e balanceamento da carteira de investimentos.",
    route: "/agents/portfolio-advisor",
    configKey: "portfolio_advisor_endpoint",
    backendFlow: "portfolio_advisor",
  },
  {
    slug: "market-pulse",
    title: "Pulso do Mercado",
    description: "Panorama geral do mercado com indicadores-chave e tendencias do dia.",
    route: "/agents/market-pulse",
    configKey: "market_pulse_endpoint",
    backendFlow: "market_pulse",
  },
] as const;

export function getAllAgentModules(): readonly AgentModule[] {
  return AGENT_CATALOG;
}

export function getAgentModuleBySlug(slug: string): AgentModule | undefined {
  return AGENT_CATALOG.find((m) => m.slug === slug);
}

export function isSlugSupported(slug: string): boolean {
  return AGENT_CATALOG.some((m) => m.slug === slug);
}

export function isModuleAvailable(
  slug: string,
  configuredKeys: Record<string, string | undefined>,
): boolean {
  const mod = getAgentModuleBySlug(slug);
  if (!mod) return false;
  const value = configuredKeys[mod.configKey];
  return typeof value === "string" && value.trim().length > 0;
}
