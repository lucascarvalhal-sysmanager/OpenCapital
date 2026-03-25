"use client";

import { doc, onSnapshot } from "firebase/firestore";
import { useCallback, useEffect, useMemo, useState } from "react";

import { apiRequest } from "../lib/api-client";
import {
  type DashboardAccuracyStatusData,
  type DashboardHistoryData,
  type DashboardHistoryFilters,
  type DashboardPerformanceData,
  type DashboardPeriod,
  mergeRealtimeSeries,
  normalizeAccuracyStatusPayload,
  normalizeHistoryPayload,
  normalizeDashboardPayload
} from "../lib/dashboard";
import { auth, db } from "../lib/firebase";
import { useAuthStore } from "../stores/auth-store";

type RealtimeDashboardPayload = {
  period?: DashboardPeriod;
  kpis?: {
    total_return_pct?: number;
    vs_cdi_multiple?: number;
    current_balance_cents?: number;
  };
  latest_point?: {
    date?: string;
    portfolio_return_pct?: number;
    cdi_return_pct?: number;
  };
  updated_at?: string;
};

export function getAccuracyStatusPath(): string {
  return "/api/v1/dashboard/accuracy-status";
}

export function createHistoryQueryString(filters: DashboardHistoryFilters, page: number): string {
  const params = new URLSearchParams();
  params.set("period", filters.period);
  if (filters.market !== "all") {
    params.set("market", filters.market);
  }
  if (filters.asset.trim()) {
    params.set("asset", filters.asset.trim());
  }
  params.set("page", String(page));
  params.set("page_size", "20");
  return params.toString();
}

export function applyRealtimePayload(
  current: DashboardPerformanceData,
  payload: RealtimeDashboardPayload
): DashboardPerformanceData {
  const nextPeriod = payload.period ?? current.period;
  if (nextPeriod !== current.period) {
    return current;
  }

  const point = payload.latest_point;
  const mergedSeries = point?.date
    ? mergeRealtimeSeries(current.series, {
        date: point.date,
        portfolioReturnPct: point.portfolio_return_pct ?? 0,
        cdiReturnPct: point.cdi_return_pct ?? 0
      })
    : current.series;

  return {
    ...current,
    kpis: {
      totalReturnPct: payload.kpis?.total_return_pct ?? current.kpis.totalReturnPct,
      vsCdiMultiple: payload.kpis?.vs_cdi_multiple ?? current.kpis.vsCdiMultiple,
      currentBalanceCents: payload.kpis?.current_balance_cents ?? current.kpis.currentBalanceCents
    },
    series: mergedSeries,
    updatedAt: payload.updated_at ?? current.updatedAt,
    pluggyBalanceCents: current.pluggyBalanceCents,
    lastPluggySyncAt: current.lastPluggySyncAt,
  };
}

export function useDashboard() {
  const uid = useAuthStore((state) => state.uid);
  const [period, setPeriod] = useState<DashboardPeriod>("30d");
  const [data, setData] = useState<DashboardPerformanceData | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [loadTimeMs, setLoadTimeMs] = useState<number | null>(null);
  const [historyFilters, setHistoryFilters] = useState<DashboardHistoryFilters>({
    period: "30d",
    market: "all",
    asset: ""
  });
  const [history, setHistory] = useState<DashboardHistoryData | null>(null);
  const [isHistoryLoading, setIsHistoryLoading] = useState<boolean>(true);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [historyPage, setHistoryPage] = useState<number>(1);
  const [accuracyStatus, setAccuracyStatus] = useState<DashboardAccuracyStatusData | null>(null);
  const [isAccuracyLoading, setIsAccuracyLoading] = useState<boolean>(true);
  const [accuracyError, setAccuracyError] = useState<string | null>(null);

  const fetchPerformance = useCallback(async (selectedPeriod: DashboardPeriod) => {
    const start = typeof performance !== "undefined" ? performance.now() : Date.now();
    setIsLoading(true);
    setError(null);

    try {
      const payload = await apiRequest<{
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
      }>(`/api/v1/dashboard/performance?period=${selectedPeriod}`);

      setData(normalizeDashboardPayload(payload, selectedPeriod));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar dashboard");
      setData(null);
    } finally {
      const end = typeof performance !== "undefined" ? performance.now() : Date.now();
      setLoadTimeMs(Math.round(end - start));
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchPerformance(period);
  }, [period, fetchPerformance]);

  const fetchHistory = useCallback(
    async (filters: DashboardHistoryFilters, page: number) => {
      setIsHistoryLoading(true);
      setHistoryError(null);

      try {
        const payload = await apiRequest<{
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
        }>(`/api/v1/dashboard/history?${createHistoryQueryString(filters, page)}`);
        setHistory(normalizeHistoryPayload(payload, filters));
      } catch (err) {
        setHistoryError(err instanceof Error ? err.message : "Falha ao carregar historico");
        setHistory(null);
      } finally {
        setIsHistoryLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    void fetchHistory(historyFilters, historyPage);
  }, [historyFilters, historyPage, fetchHistory]);

  const fetchAccuracyStatus = useCallback(async () => {
    setIsAccuracyLoading(true);
    setAccuracyError(null);

    try {
      const payload = await apiRequest<{
        accuracy_available?: boolean;
        accuracy_rate_pct?: number | null;
        accuracy_sample_size?: number;
        accuracy_formula_hint?: string;
        last_data_update_at?: string | null;
        stale_data?: boolean;
        stale_threshold_hours?: number;
        fallback_message?: string | null;
        updated_at?: string;
      }>(getAccuracyStatusPath());

      setAccuracyStatus(normalizeAccuracyStatusPayload(payload));
    } catch (err) {
      setAccuracyError(err instanceof Error ? err.message : "Falha ao carregar assertividade");
      setAccuracyStatus(null);
    } finally {
      setIsAccuracyLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchAccuracyStatus();
  }, [fetchAccuracyStatus]);

  useEffect(() => {
    if (!db) {
      return;
    }

    const authUid = auth?.currentUser?.uid ?? uid;
    if (!authUid) {
      return;
    }

    // Firestore rules only allow reads under users/{uid}/...
    const ref = doc(db, "users", authUid, "dashboard", "performance");
    const unsubscribe = onSnapshot(
      ref,
      (snapshot) => {
        const payload = snapshot.data() as RealtimeDashboardPayload | undefined;
        if (!payload) {
          return;
        }

        setData((current) => {
          if (!current) {
            return current;
          }
          return applyRealtimePayload(current, payload);
        });
      },
      (snapshotError) => {
        if (snapshotError.code === "permission-denied") {
          return;
        }
        console.error("dashboard realtime listener failed", snapshotError);
      }
    );

    return () => unsubscribe();
  }, [uid]);

  const isSlowLoad = useMemo(() => (loadTimeMs ?? 0) > 3000, [loadTimeMs]);

  return {
    period,
    data,
    isLoading,
    error,
    loadTimeMs,
    isSlowLoad,
    setPeriod,
    history,
    historyFilters,
    historyPage,
    isHistoryLoading,
    historyError,
    accuracyStatus,
    isAccuracyLoading,
    accuracyError,
    setHistoryFilters: (next: Partial<DashboardHistoryFilters>) => {
      setHistoryPage(1);
      setHistoryFilters((current) => ({ ...current, ...next }));
    },
    setHistoryPage,
    reload: () => fetchPerformance(period),
    reloadHistory: () => fetchHistory(historyFilters, historyPage),
    reloadAccuracyStatus: fetchAccuracyStatus
  };
}
