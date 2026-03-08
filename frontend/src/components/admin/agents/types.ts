export type AgentStatus = "active" | "inactive";

export type AgentMarket = "B3" | "indice" | "cripto";

export type AdminAgent = {
  id: string;
  name: string;
  description: string;
  type: string;
  markets: AgentMarket[];
  status: AgentStatus;
  engine_endpoint: string;
  config: Record<string, unknown>;
  created_at?: string;
  updated_at?: string;
  created_by?: string;
};

export type AdminAgentPayload = {
  name: string;
  description: string;
  type: string;
  markets: AgentMarket[];
  status: AgentStatus;
  engine_endpoint: string;
  config: Record<string, unknown>;
};
