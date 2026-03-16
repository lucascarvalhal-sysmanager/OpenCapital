export type DashboardPeriod = "7d" | "30d" | "90d" | "ytd" | "all";

export type DashboardSeriesPoint = {
  date: string;
  portfolioReturnPct: number;
  cdiReturnPct: number;
};

export type DashboardPerformanceData = {
  kpis: {
    totalReturnPct: number;
    vsCdiMultiple: number;
    currentBalanceCents: number;
  };
  series: DashboardSeriesPoint[];
  period: DashboardPeriod;
  emptyState: boolean;
  updatedAt: string;
  pluggyBalanceCents: number | null;
  lastPluggySyncAt: string | null;
};

export type DashboardHistoryFilters = {
  period: DashboardPeriod;
  market: "all" | "b3" | "indice" | "cripto";
  asset: string;
};

export type DashboardHistoryItem = {
  operationId: string;
  timestamp: string;
  asset: string;
  market: string;
  entryPriceCents: number;
  exitPriceCents: number;
  volume: number;
  pnlCents: number;
  source?: string;
};

export type DashboardHistoryData = {
  items: DashboardHistoryItem[];
  filters: DashboardHistoryFilters;
  pagination: {
    page: number;
    pageSize: number;
    total: number;
    totalPages: number;
  };
  emptyState: boolean;
  updatedAt: string;
};

export type DashboardAccuracyStatusData = {
  accuracyAvailable: boolean;
  accuracyRatePct: number | null;
  accuracySampleSize: number;
  successRatePct: number | null;
  totalCalls: number;
  totalResults: number;
  accuracyFormulaHint: string;
  lastDataUpdateAt: string | null;
  staleData: boolean;
  staleThresholdHours: number;
  fallbackMessage: string | null;
  updatedAt: string;
};

type RawDashboardPayload = {
  kpis?: {
    total_return_pct?: number;
    vs_cdi_multiple?: number;
    current_balance_cents?: number;
  };
  series?: Array<{
    date?: string;
    portfolio_return_pct?: number;
    cdi_return_pct?: number;
  }>;
  period?: DashboardPeriod;
  empty_state?: boolean;
  updated_at?: string;
  pluggy_balance_cents?: number | null;
  last_pluggy_sync_at?: string | null;
};

type RawHistoryPayload = {
  items?: Array<{
    operation_id?: string;
    timestamp?: string;
    asset?: string;
    market?: string;
    entry_price_cents?: number;
    exit_price_cents?: number;
    volume?: number;
    pnl_cents?: number;
    source?: string;
  }>;
  filters?: {
    period?: DashboardPeriod;
    market?: string | null;
    asset?: string | null;
  };
  pagination?: {
    page?: number;
    page_size?: number;
    total?: number;
    total_pages?: number;
  };
  empty_state?: boolean;
  updated_at?: string;
};

type RawAccuracyStatusPayload = {
  accuracy_available?: boolean;
  accuracy_rate_pct?: number | null;
  accuracy_sample_size?: number;
  success_rate_pct?: number | null;
  total_calls?: number;
  total_results?: number;
  accuracy_formula_hint?: string;
  last_data_update_at?: string | null;
  stale_data?: boolean;
  stale_threshold_hours?: number;
  fallback_message?: string | null;
  updated_at?: string;
};

export function normalizeDashboardPayload(
  payload: RawDashboardPayload,
  selectedPeriod: DashboardPeriod
): DashboardPerformanceData {
  return {
    kpis: {
      totalReturnPct: payload.kpis?.total_return_pct ?? 0,
      vsCdiMultiple: payload.kpis?.vs_cdi_multiple ?? 0,
      currentBalanceCents: payload.kpis?.current_balance_cents ?? 0
    },
    series: (payload.series ?? []).map((point) => ({
      date: point.date ?? "",
      portfolioReturnPct: point.portfolio_return_pct ?? 0,
      cdiReturnPct: point.cdi_return_pct ?? 0
    })),
    period: payload.period ?? selectedPeriod,
    emptyState: payload.empty_state ?? false,
    updatedAt: payload.updated_at ?? new Date().toISOString(),
    pluggyBalanceCents: payload.pluggy_balance_cents ?? null,
    lastPluggySyncAt: payload.last_pluggy_sync_at ?? null,
  };
}

export function mergeRealtimeSeries(
  currentSeries: DashboardSeriesPoint[],
  nextPoint: DashboardSeriesPoint
): DashboardSeriesPoint[] {
  const withoutCurrentDate = currentSeries.filter((item) => item.date !== nextPoint.date);
  const merged = [...withoutCurrentDate, nextPoint];
  return merged.sort((a, b) => a.date.localeCompare(b.date));
}

export function normalizeHistoryPayload(
  payload: RawHistoryPayload,
  selectedFilters: DashboardHistoryFilters
): DashboardHistoryData {
  const market = (payload.filters?.market ?? selectedFilters.market) || "all";

  return {
    items: (payload.items ?? []).map((item) => ({
      operationId: item.operation_id ?? "",
      timestamp: item.timestamp ?? "",
      asset: item.asset ?? "",
      market: item.market ?? "",
      entryPriceCents: item.entry_price_cents ?? 0,
      exitPriceCents: item.exit_price_cents ?? 0,
      volume: item.volume ?? 0,
      pnlCents: item.pnl_cents ?? 0,
      source: item.source,
    })),
    filters: {
      period: payload.filters?.period ?? selectedFilters.period,
      market: market as DashboardHistoryFilters["market"],
      asset: payload.filters?.asset ?? selectedFilters.asset,
    },
    pagination: {
      page: payload.pagination?.page ?? 1,
      pageSize: payload.pagination?.page_size ?? 20,
      total: payload.pagination?.total ?? 0,
      totalPages: payload.pagination?.total_pages ?? 1,
    },
    emptyState: payload.empty_state ?? false,
    updatedAt: payload.updated_at ?? new Date().toISOString(),
  };
}

export function normalizeAccuracyStatusPayload(
  payload: RawAccuracyStatusPayload
): DashboardAccuracyStatusData {
  return {
    accuracyAvailable: payload.accuracy_available ?? false,
    accuracyRatePct: payload.accuracy_rate_pct ?? null,
    accuracySampleSize: payload.accuracy_sample_size ?? 0,
    successRatePct: payload.success_rate_pct ?? null,
    totalCalls: payload.total_calls ?? 0,
    totalResults: payload.total_results ?? 0,
    accuracyFormulaHint:
      payload.accuracy_formula_hint ?? "acertos / recomendacoes_com_resultado * 100",
    lastDataUpdateAt: payload.last_data_update_at ?? null,
    staleData: payload.stale_data ?? false,
    staleThresholdHours: payload.stale_threshold_hours ?? 24,
    fallbackMessage:
      payload.fallback_message ?? "Disponivel quando agentes estiverem operacionais",
    updatedAt: payload.updated_at ?? new Date().toISOString(),
  };
}

export function formatCurrencyFromCents(cents: number): string {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL"
  }).format(cents / 100);
}

export function formatDateTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "-";
  }
  return date.toLocaleString("pt-BR");
}

export function formatPercent(value: number): string {
  return `${value.toFixed(2)}%`;
}

export function formatMultiple(value: number): string {
  return `${value.toFixed(2)}x`;
}

export function getPeriodLabel(period: DashboardPeriod): string {
  const labels: Record<DashboardPeriod, string> = {
    "7d": "7d",
    "30d": "30d",
    "90d": "90d",
    ytd: "YTD",
    all: "Todos"
  };
  return labels[period];
}
