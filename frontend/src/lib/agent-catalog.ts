import type { LucideIcon } from "lucide-react";

import { resolveColorClasses, resolveIcon } from "./agent-icons";

export type AgentFromAPI = {
  id: string;
  name: string;
  slug: string;
  tagline: string;
  description: string;
  features: string[];
  ctaText: string;
  icon: string;
  color: string;
  status: "active" | "inactive";
  available: boolean;
};

export type AgentVisualConfig = {
  Icon: LucideIcon;
  colorClasses: { text: string; bg: string; border: string };
  supportsImage: boolean;
  inputPlaceholder: string;
};

export type AgentCatalogEntry = AgentFromAPI & AgentVisualConfig;

const SLUG_CONFIG: Record<string, { supportsImage: boolean; inputPlaceholder: string }> = {
  "image-analysis": {
    supportsImage: true,
    inputPlaceholder: "Descreva o que voce quer analisar na imagem...",
  },
  "print-and-trade": {
    supportsImage: true,
    inputPlaceholder: "Envie o print do grafico para receber a recomendacao...",
  },
};

const DEFAULT_SLUG_CONFIG = {
  supportsImage: false,
  inputPlaceholder: "Digite sua mensagem...",
};

export function mergeWithVisual(agent: AgentFromAPI): AgentCatalogEntry {
  const slugCfg = SLUG_CONFIG[agent.slug] ?? DEFAULT_SLUG_CONFIG;
  return {
    ...agent,
    Icon: resolveIcon(agent.icon),
    colorClasses: resolveColorClasses(agent.color),
    ...slugCfg,
  };
}
