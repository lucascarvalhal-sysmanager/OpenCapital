export type AuditMetricsResponse = {
  summary: {
    total_calls: number;
    success_calls: number;
    error_calls: number;
    total_tokens: number;
    estimated_cost_usd: number;
    avg_duration_ms: number;
  };
  calls_by_agent: Array<{
    agent_slug: string;
    agent_name: string;
    total: number;
    success: number;
    error: number;
    tokens: number;
    estimated_cost_usd: number;
    avg_duration_ms: number;
  }>;
  tokens_by_day: Array<{
    date: string;
    tokens: number;
  }>;
  calls_by_day: Array<{
    date: string;
    total: number;
    success: number;
    error: number;
  }>;
  top_users: Array<{
    user_id: string;
    user_name: string;
    total_tokens: number;
    total_calls: number;
    estimated_cost_usd: number;
  }>;
};

export type TopAssetsResponse = {
  assets: Array<{
    symbol: string;
    count: number;
    decisions: Record<string, number>;
  }>;
  total_unique: number;
};

export type AdminAuditLog = {
  id: string;
  timestamp: string;
  agent_id: string;
  agent_name?: string;
  user_id: string;
  user_name?: string;
  request_id: string;
  action: string;
  status: string;
  justification?: string;
  input_data?: unknown;
  decision?: unknown;
  result?: unknown;
};

export type AdminAuditLogsResponse = {
  logs: AdminAuditLog[];
  pagination: {
    page: number;
    page_size: number;
    total: number;
    total_pages: number;
    has_next: boolean;
  };
  filters: {
    agent_id?: string | null;
    user_id?: string | null;
    request_id?: string | null;
    action?: string | null;
    date_from?: string | null;
    date_to?: string | null;
  };
};
