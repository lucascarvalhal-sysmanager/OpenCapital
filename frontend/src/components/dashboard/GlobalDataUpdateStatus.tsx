"use client";

import { useEffect, useState } from "react";

import { apiRequest } from "../../lib/api-client";
import { normalizeAccuracyStatusPayload, type DashboardAccuracyStatusData } from "../../lib/dashboard";
import { DataUpdateStatus } from "./DataUpdateStatus";

export function GlobalDataUpdateStatus() {
  const [data, setData] = useState<DashboardAccuracyStatusData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setIsLoading(true);
      setError(null);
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
        }>("/api/v1/dashboard/accuracy-status");

        if (cancelled) {
          return;
        }

        setData(normalizeAccuracyStatusPayload(payload));
      } catch (loadError) {
        if (!cancelled) {
          setError(loadError instanceof Error ? loadError.message : "Falha ao carregar status");
          setData(null);
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    void load();

    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <section className="mx-auto max-w-6xl px-6 pt-6">
      <DataUpdateStatus
        lastDataUpdateAt={data?.lastDataUpdateAt ?? null}
        staleData={data?.staleData ?? false}
        staleThresholdHours={data?.staleThresholdHours ?? 24}
        isLoading={isLoading}
        error={error}
      />
    </section>
  );
}
