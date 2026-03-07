"use client";

import { Activity, Brain, Layers } from "lucide-react";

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
    <main className="texture-dot-grid min-h-screen">
      <div className="mx-auto max-w-6xl space-y-6 p-6">
        {/* Dashboard header */}
        <header className="animate-capital-reveal space-y-1">
          <h1 className="text-h2 font-bold text-foreground">Dashboard</h1>
          <p className="text-sm text-muted-foreground">
            Acompanhe performance, operacoes e evolucao da sua carteira.
          </p>
        </header>

        <div className="divider-gradient" />

        {/* Status cards */}
        <section className="stagger-children grid gap-4 lg:grid-cols-2">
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

        <div className="divider-dashed" />

        <OperationsHistoryTable
          data={history}
          filters={historyFilters}
          isLoading={isHistoryLoading}
          error={historyError}
          onFiltersChange={setHistoryFilters}
          onPageChange={setHistoryPage}
          onRetry={reloadHistory}
        />

        <div className="divider-gradient" />

        {/* Ecossistema de IAs */}
        <section className="animate-fade-in rounded-xl border border-border bg-card p-6">
          <div className="flex items-center gap-3">
            <div className="flex size-10 items-center justify-center rounded-xl bg-primary/10">
              <Brain className="size-5 text-primary" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-foreground">Ecossistema de IAs</h2>
              <p className="text-sm text-muted-foreground">Agentes operacionais e analistas.</p>
            </div>
          </div>

          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            <div className="flex items-center gap-3 rounded-lg border border-border bg-muted/30 p-3">
              <Activity className="size-4 text-profit" />
              <div>
                <p className="text-sm font-medium text-foreground">Trading Agent</p>
                <p className="text-caption text-muted-foreground">Execucao automatica</p>
              </div>
            </div>
            <div className="flex items-center gap-3 rounded-lg border border-border bg-muted/30 p-3">
              <Layers className="size-4 text-info" />
              <div>
                <p className="text-sm font-medium text-foreground">Analysis Agent</p>
                <p className="text-caption text-muted-foreground">Analise tecnica</p>
              </div>
            </div>
            <div className="flex items-center gap-3 rounded-lg border border-border bg-muted/30 p-3">
              <Brain className="size-4 text-caution" />
              <div>
                <p className="text-sm font-medium text-foreground">Risk Agent</p>
                <p className="text-caption text-muted-foreground">Gestao de risco</p>
              </div>
            </div>
          </div>
        </section>

        {/* HUD Footer */}
        <footer className="flex items-center justify-between py-4 text-caption text-muted-foreground">
          <span className="font-mono">OPENCAPITAL v0.1.0</span>
          <span className="font-mono">LATENCY &lt;50ms &bull; UPTIME 99.9%</span>
        </footer>
      </div>
    </main>
  );
}
