export type AgentStatus = "active" | "inactive";

export type AgentMarket = "B3" | "indice" | "cripto";

export type InteractionMode = "conversation" | "action";

export type TransportMode = "request_response" | "stream";

export type ResultMode = "markdown" | "structured_json";

export type AdminAgent = {
  id: string;
  name: string;
  description: string;
  type: string;
  markets: AgentMarket[];
  status: AgentStatus;
  runtimeEndpoint: string;
  appName?: string | null;
  interactionMode: InteractionMode;
  transportMode: TransportMode;
  resultMode: ResultMode;
  rendererKey?: string | null;
  supportsSession: boolean;
  inputSchema?: Record<string, unknown> | null;
  config: Record<string, unknown>;
  createdAt?: string;
  updatedAt?: string;
  createdBy?: string;
};

export type AdminAgentPayload = {
  name: string;
  description: string;
  type: string;
  markets: AgentMarket[];
  status: AgentStatus;
  runtimeEndpoint: string;
  appName?: string | null;
  interactionMode: InteractionMode;
  transportMode: TransportMode;
  resultMode: ResultMode;
  rendererKey?: string | null;
  supportsSession: boolean;
  inputSchema?: Record<string, unknown> | null;
  config: Record<string, unknown>;
};
