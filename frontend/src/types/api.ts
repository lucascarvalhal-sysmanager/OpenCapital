export interface Meta {
  timestamp: string;
  requestId: string;
}

export interface PaginationMeta {
  page: number;
  pageSize: number;
  total: number;
  totalPages: number;
}

export interface ErrorDetail {
  code: string;
  detail: string;
  field?: string;
  fields?: Record<string, string>[];
}

export interface ApiResponse<T = unknown> {
  data?: T;
  error?: ErrorDetail;
  meta: Meta;
}

export interface PaginatedResponse<T = unknown> extends ApiResponse<T[]> {
  meta: Meta & PaginationMeta;
}

export interface HealthData {
  status: string;
  db: string;
  redis: string;
  agentEngine: string;
}
