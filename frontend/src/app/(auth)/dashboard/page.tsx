"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  ChevronRight,
} from "lucide-react";

import { AgentAccuracyCard } from "@/components/dashboard/AgentAccuracyCard";
import { DataUpdateStatus } from "@/components/dashboard/DataUpdateStatus";
import { OperationsHistoryTable } from "@/components/dashboard/OperationsHistoryTable";
import { PerformanceDashboard } from "@/components/dashboard/PerformanceDashboard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useDashboard } from "@/hooks/use-dashboard";
import { useAuthStore } from "@/stores/auth-store";
import { apiRequest } from "@/lib/api-client";
import type { AgentCatalogEntry, AgentFromAPI } from "@/lib/agent-catalog";
import { mergeWithVisual } from "@/lib/agent-catalog";
import { cn } from "@/lib/utils";

function AgentCardComponent({ agent }: { agent: AgentCatalogEntry }) {
  const Icon = agent.Icon;
  const colors = agent.colorClasses;

  return (
    <Link href={`/agents/${agent.slug}`} className="group">
      <Card className="h-full border border-border transition-all hover:border-border-hover hover:shadow-glow">
        <CardHeader className="space-y-2">
          <div className="flex items-center justify-between">
            <div className={cn("flex size-10 items-center justify-center rounded-xl", colors.bg)}>
              <Icon className={cn("size-5", colors.text)} />
            </div>
            <Badge
              variant="outline"
              className="text-caption border-profit/30 text-profit"
            >
              <span className="mr-1.5 inline-block size-1.5 rounded-full bg-profit" />
              ATIVO
            </Badge>
          </div>
          <div>
            <CardTitle className="text-base font-bold">{agent.name}</CardTitle>
            <p className={cn("text-data font-semibold", colors.text)}>{agent.tagline}</p>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-data text-muted-foreground">{agent.description}</p>

          <ul className="space-y-1.5">
            {agent.features.map((feature) => (
              <li key={feature} className="flex items-start gap-2 text-data text-muted-foreground">
                <span className={cn("mt-1.5 inline-block size-1.5 shrink-0 rounded-full", colors.text.replace("text-", "bg-"))} />
                {feature}
              </li>
            ))}
          </ul>

          <div
            className="flex w-full items-center justify-between rounded-lg border border-border px-4 py-2.5 text-data font-medium text-foreground transition-colors group-hover:bg-muted/50"
          >
            {agent.ctaText}
            <ChevronRight className="size-4 text-muted-foreground transition-transform group-hover:translate-x-0.5" />
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}

type AgentsPayload = { agents?: AgentFromAPI[] };

export default function DashboardPage() {
  const email = useAuthStore((s) => s.email);
  const displayName = email?.split("@")[0] ?? "Trader";

  const [agents, setAgents] = useState<AgentCatalogEntry[]>([]);
  const [isAgentsLoading, setIsAgentsLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function loadAgents() {
      try {
        const payload = await apiRequest<AgentsPayload>("/api/v1/agents");
        if (cancelled) return;
        setAgents((payload.agents ?? []).map(mergeWithVisual));
      } catch {
        // silently fail — dashboard still works without agents
      } finally {
        if (!cancelled) setIsAgentsLoading(false);
      }
    }
    void loadAgents();
    return () => { cancelled = true; };
  }, []);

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
    reloadAccuracyStatus,
  } = useDashboard();

  return (
    <main className="texture-dot-grid min-h-screen">
      <div className="mx-auto max-w-7xl space-y-6 p-6">
        {/* Welcome bar */}
        <header className="animate-capital-reveal flex items-center gap-4 rounded-xl border border-border bg-card p-4">
          <div className="flex size-12 items-center justify-center rounded-full bg-primary/20 text-h3 text-primary">
            {displayName.charAt(0).toUpperCase()}
          </div>
          <div className="flex-1">
            <p className="text-data text-muted-foreground">Bem-vindo de volta,</p>
            <p className="text-h3 text-foreground capitalize">{displayName}</p>
          </div>
          <div className="hidden items-center gap-3 sm:flex">
            <Badge variant="outline" className="border-profit/30 text-profit">
              <span className="mr-1.5 inline-block size-1.5 rounded-full bg-profit animate-pulse-green" />
              Online
            </Badge>
            <span className="text-data text-muted-foreground">Plano Pro</span>
          </div>
        </header>

        {/* Main grid: Agents (2/3) + Sidebar (1/3) */}
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Left: Ecossistema de IAs */}
          <section className="space-y-4 lg:col-span-2">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-overline uppercase tracking-wider text-muted-foreground">
                  Ecossistema de IAs
                </h2>
              </div>
              {!isAgentsLoading && agents.length > 0 && (
                <span className="text-data text-muted-foreground">
                  <span className="font-mono">{agents.length}</span> ferramentas disponiveis
                </span>
              )}
            </div>

            {isAgentsLoading ? (
              <div className="grid gap-4 sm:grid-cols-2">
                <Skeleton className="h-72 w-full rounded-xl" />
                <Skeleton className="h-72 w-full rounded-xl" />
              </div>
            ) : agents.length === 0 ? (
              <p className="text-data text-muted-foreground">Nenhum agente disponivel.</p>
            ) : (
              <div className="stagger-children grid gap-4 sm:grid-cols-2">
                {agents.map((agent) => (
                  <AgentCardComponent key={agent.slug} agent={agent} />
                ))}
              </div>
            )}
          </section>

          {/* Right: Dados operacionais */}
          <aside className="space-y-4 lg:col-span-1">
            <h2 className="text-overline uppercase tracking-wider text-muted-foreground">
              Seus dados
            </h2>

            <div className="stagger-children space-y-4">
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

              {/* Performance compacto */}
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-data">Performance</CardTitle>
                    <Button variant="ghost" size="xs" className="gap-1 text-primary">
                      Ver completo <ArrowRight className="size-3" />
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  {data && !data.emptyState ? (
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <span className="text-data text-muted-foreground">Rentabilidade</span>
                        <span className={cn(
                          "font-mono text-data font-semibold",
                          data.kpis.totalReturnPct >= 0 ? "text-profit" : "text-loss"
                        )}>
                          {data.kpis.totalReturnPct >= 0 ? "+" : ""}
                          {data.kpis.totalReturnPct.toFixed(2)}%
                        </span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-data text-muted-foreground">vs CDI</span>
                        <span className="font-mono text-data font-semibold">
                          {data.kpis.vsCdiMultiple.toFixed(2)}x
                        </span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-data text-muted-foreground">Saldo</span>
                        <span className="font-mono text-data font-semibold">
                          {(data.kpis.currentBalanceCents / 100).toLocaleString("pt-BR", {
                            style: "currency",
                            currency: "BRL",
                          })}
                        </span>
                      </div>
                    </div>
                  ) : (
                    <p className="text-data text-muted-foreground">
                      Dados de performance serao exibidos quando disponiveis.
                    </p>
                  )}
                </CardContent>
              </Card>
            </div>
          </aside>
        </div>

        <div className="divider-gradient" />

        {/* Performance completo */}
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

        {/* Historico de operacoes */}
        <OperationsHistoryTable
          data={history}
          filters={historyFilters}
          isLoading={isHistoryLoading}
          error={historyError}
          onFiltersChange={setHistoryFilters}
          onPageChange={setHistoryPage}
          onRetry={reloadHistory}
        />

        {/* HUD Footer */}
        <footer className="flex items-center justify-between py-4 text-caption text-muted-foreground">
          <span className="font-mono">OPENCAPITAL v0.1.0</span>
          <span className="font-mono">LATENCY &lt;50ms &bull; UPTIME 99.9%</span>
        </footer>
      </div>
    </main>
  );
}
