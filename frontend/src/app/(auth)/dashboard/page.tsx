"use client";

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
    reloadHistory
  } = useDashboard();

  return (
    <main className="mx-auto max-w-6xl space-y-6 p-6">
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
