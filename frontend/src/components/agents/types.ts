export type AgentStatus = "active" | "inactive";

export type AgentSummary = {
  id: string;
  name: string;
  description: string;
  type: string;
  markets: string[];
  status: AgentStatus;
};

export type AgentDetail = AgentSummary & {
  config: Record<string, unknown>;
};

export type AgentFiltersValue = {
  market: "all" | "B3" | "indice" | "cripto";
  type: string;
};
