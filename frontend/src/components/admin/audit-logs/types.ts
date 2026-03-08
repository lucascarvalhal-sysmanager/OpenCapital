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
