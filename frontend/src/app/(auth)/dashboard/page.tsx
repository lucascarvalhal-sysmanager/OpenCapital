"use client";

import { AgentAccuracyCard } from "@/components/dashboard/AgentAccuracyCard";
import { DataUpdateStatus } from "@/components/dashboard/DataUpdateStatus";
import { OperationsHistoryTable } from "@/components/dashboard/OperationsHistoryTable";
import { PerformanceDashboard } from "@/components/dashboard/PerformanceDashboard";
import { useDashboard } from "@/hooks/use-dashboard";

export default function DashboardPage() {
  const {
    data,
    period,
    isLoading,
    error,
    isSlowLoad,
    setPeriod,
    reload,
    history,
    historyFilters,
    isHistoryLoading,
    historyError,
    setHistoryFilters,
    setHistoryPage,
    reloadHistory,
    accuracyStatus,
    isAccuracyLoading,
    accuracyError,
    reloadAccuracyStatus
  } = useDashboard();

  return (
    <main className="mx-auto max-w-6xl space-y-6 p-6">
      <section className="grid gap-4 lg:grid-cols-2">
        <AgentAccuracyCard
          data={accuracyStatus}
          isLoading={isAccuracyLoading}
          error={accuracyError}
          onRetry={reloadAccuracyStatus}
        />
        <DataUpdateStatus
          lastDataUpdateAt={accuracyStatus?.lastDataUpdateAt ?? null}
          staleData={accuracyStatus?.staleData ?? false}
          staleThresholdHours={accuracyStatus?.staleThresholdHours ?? 24}
          isLoading={isAccuracyLoading}
          error={accuracyError}
        />
      </section>

      <PerformanceDashboard
        data={data}
        period={period}
        isLoading={isLoading}
        error={error}
        isSlowLoad={isSlowLoad}
        onPeriodChange={setPeriod}
        onRetry={reload}
      />

      <OperationsHistoryTable
        data={history}
        filters={historyFilters}
        isLoading={isHistoryLoading}
        error={historyError}
        onFiltersChange={setHistoryFilters}
        onPageChange={setHistoryPage}
        onRetry={reloadHistory}
      />

      <section className="rounded-xl border border-border bg-card p-6">
        <h2 className="text-h3">Ecossistema de IAs</h2>
        <p className="mt-2 text-muted-foreground">
          Esta secao permanece logo abaixo do comparativo de performance, conforme diretriz de UX
          &quot;resultado visivel primeiro&quot;.
        </p>
      </section>
    </main>
  );
}
