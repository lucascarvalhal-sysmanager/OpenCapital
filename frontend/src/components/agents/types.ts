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
  resultMode?: string;
  rendererKey?: string | null;
};

export type AgentFiltersValue = {
  market: "all" | "B3" | "indice" | "cripto";
  type: string;
};

export type AgentStreamEventType = "agent_thinking" | "agent_response" | "agent_error";

export type AgentStreamEvent = {
  type: AgentStreamEventType;
  payload: Record<string, unknown>;
};
