"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  ChevronRight,
  Crosshair,
  Sparkles,
  TrendingUp,
  Zap,
} from "lucide-react";

import { AgentAccuracyCard } from "@/components/dashboard/AgentAccuracyCard";
import { KlarifeedSection } from "@/components/dashboard/KlarifeedSection";
import { DataUpdateStatus } from "@/components/dashboard/DataUpdateStatus";
import { OperationsHistoryTable } from "@/components/dashboard/OperationsHistoryTable";
import { PerformanceDashboard } from "@/components/dashboard/PerformanceDashboard";
import { GamificationSidebar } from "@/components/gamification/GamificationSidebar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useDashboard } from "@/hooks/use-dashboard";
import { useProfile } from "@/hooks/use-profile";
import { useAuthStore } from "@/stores/auth-store";
import { apiRequest } from "@/lib/api-client";
import type { AgentCatalogEntry, AgentFromAPI } from "@/lib/agent-catalog";
import { mergeWithVisual } from "@/lib/agent-catalog";
import { cn } from "@/lib/utils";

/* ─── Agent Card ─── */

function AgentCardComponent({ agent, index }: { agent: AgentCatalogEntry; index: number }) {
  const Icon = agent.Icon;
  const colors = agent.colorClasses;

  return (
    <Link
      href={`/agents/${agent.slug}`}
      className="group"
      style={{ animationDelay: `${index * 80}ms` }}
    >
      <div className="relative h-full overflow-hidden rounded-xl border border-border/60 bg-card transition-all duration-300 hover:border-border-hover hover:shadow-glow">
        {/* Top gradient accent line */}
        <div
          className={cn(
            "absolute inset-x-0 top-0 h-[2px] opacity-60 transition-opacity group-hover:opacity-100",
            colors.bg,
          )}
        />

        <div className="p-5">
          {/* Header row */}
          <div className="flex items-start justify-between">
            <div
              className={cn(
                "flex size-11 items-center justify-center rounded-xl border border-border/40 transition-shadow group-hover:shadow-glow",
                colors.bg,
              )}
            >
              <Icon className={cn("size-5", colors.text)} />
            </div>
            <Badge
              variant="outline"
              className="border-profit/20 text-[10px] uppercase tracking-widest text-profit"
            >
              <span className="mr-1.5 inline-block size-1 rounded-full bg-profit animate-pulse-green" />
              Ativo
            </Badge>
          </div>

          {/* Title + tagline */}
          <div className="mt-4">
            <h3 className="text-base font-semibold tracking-tight text-foreground">
              {agent.name}
            </h3>
            <p className={cn("mt-0.5 text-data font-medium", colors.text)}>
              {agent.tagline}
            </p>
          </div>

          {/* Description */}
          <p className="mt-3 text-data leading-relaxed text-muted-foreground">
            {agent.description}
          </p>

          {/* Features */}
          <ul className="mt-3 space-y-1">
            {agent.features.map((feature) => (
              <li
                key={feature}
                className="flex items-start gap-2 text-[13px] text-muted-foreground/80"
              >
                <span
                  className={cn(
                    "mt-[7px] inline-block size-1 shrink-0 rounded-full",
                    colors.text.replace("text-", "bg-"),
                  )}
                />
                {feature}
              </li>
            ))}
          </ul>

          {/* CTA */}
          <div className="mt-4 flex items-center justify-between rounded-lg border border-border/40 bg-background/50 px-4 py-2.5 text-data font-medium text-foreground transition-all group-hover:border-border-hover group-hover:bg-muted/30">
            {agent.ctaText}
            <ChevronRight className="size-4 text-muted-foreground transition-transform group-hover:translate-x-1" />
          </div>
        </div>
      </div>
    </Link>
  );
}

/* ─── KPI Metric ─── */

function KpiMetric({
  label,
  value,
  valueColor,
  icon: MetricIcon,
}: {
  label: string;
  value: string;
  valueColor?: string;
  icon: typeof TrendingUp;
}) {
  return (
    <div className="flex items-center gap-3">
      <div className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-primary/10">
        <MetricIcon className="size-4 text-primary" />
      </div>
      <div className="min-w-0">
        <p className="text-[11px] uppercase tracking-wider text-muted-foreground/70">{label}</p>
        <p className={cn("font-mono text-data font-semibold", valueColor ?? "text-foreground")}>
          {value}
        </p>
      </div>
    </div>
  );
}

/* ─── Page ─── */

type AgentsPayload = { agents?: AgentFromAPI[] };

export default function DashboardPage() {
  const email = useAuthStore((s) => s.email);
  const { data: profile } = useProfile();
  const displayName = profile?.userName ?? email?.split("@")[0] ?? "Trader";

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
    return () => {
      cancelled = true;
    };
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

  const hasKpis = data && !data.emptyState;

  return (
    <main className="texture-dot-grid min-h-screen">
      <div className="mx-auto max-w-7xl space-y-8 px-4 py-6 sm:px-6">
        {/* ═══ HERO WELCOME ═══ */}
        <header className="animate-capital-reveal relative overflow-hidden rounded-2xl border border-border/40 bg-card">
          {/* Gradient surface overlay */}
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-br from-primary/[0.04] via-transparent to-transparent" />
          {/* Subtle scanline texture */}
          <div className="pointer-events-none absolute inset-0 texture-scanlines opacity-50" />

          <div className="relative flex items-center gap-5 p-5 sm:p-6">
            {/* Avatar ring with glow */}
            <div className="relative">
              <div className="absolute -inset-1 rounded-full bg-gradient-to-br from-emerald-deep to-mint-glow opacity-30 blur-sm" />
              <div className="relative flex size-14 items-center justify-center rounded-full border border-primary/30 bg-gradient-to-br from-emerald-deep/80 to-signal-green text-h3 font-bold text-capital-white">
                {displayName.charAt(0).toUpperCase()}
              </div>
            </div>

            <div className="min-w-0 flex-1">
              <p className="text-[11px] uppercase tracking-[0.15em] text-muted-foreground/60">
                Bem-vindo de volta
              </p>
              <p className="truncate text-h3 font-semibold tracking-tight text-foreground capitalize">
                {displayName}
              </p>
            </div>

            <div className="hidden items-center gap-4 sm:flex">
              <Badge
                variant="outline"
                className="border-profit/25 bg-profit/5 text-[10px] uppercase tracking-widest text-profit"
              >
                <span className="mr-1.5 inline-block size-1.5 rounded-full bg-profit animate-pulse-green" />
                Online
              </Badge>
              <div className="h-5 w-px bg-border/60" />
              <span className="flex items-center gap-1.5 text-data text-muted-foreground/70">
                <Sparkles className="size-3" />
                Plano Pro
              </span>
            </div>
          </div>
        </header>

        {/* ═══ KPI STRIP ═══ */}
        {hasKpis && (
          <div className="animate-capital-reveal grid grid-cols-1 gap-3 sm:grid-cols-3" style={{ animationDelay: "100ms" }}>
            <div className="rounded-xl border border-border/40 bg-card/80 px-4 py-3.5">
              <KpiMetric
                label="Rentabilidade"
                value={`${data.kpis.totalReturnPct >= 0 ? "+" : ""}${data.kpis.totalReturnPct.toFixed(2)}%`}
                valueColor={data.kpis.totalReturnPct >= 0 ? "text-profit" : "text-loss"}
                icon={TrendingUp}
              />
            </div>
            <div className="rounded-xl border border-border/40 bg-card/80 px-4 py-3.5">
              <KpiMetric
                label="vs CDI"
                value={`${data.kpis.vsCdiMultiple.toFixed(2)}x`}
                icon={Crosshair}
              />
            </div>
            <div className="rounded-xl border border-border/40 bg-card/80 px-4 py-3.5">
              <KpiMetric
                label="Saldo"
                value={(data.kpis.currentBalanceCents / 100).toLocaleString("pt-BR", {
                  style: "currency",
                  currency: "BRL",
                })}
                icon={Zap}
              />
            </div>
          </div>
        )}

        {/* ═══ MAIN GRID: Klarifeed + Agents + Sidebar ═══ */}
        <div className="grid gap-8 lg:grid-cols-3">
          {/* ─── Left: Klarifeed + Agent Ecosystem ─── */}
          <section className="space-y-8 lg:col-span-2">
            {/* ═══ KLARIFEED ═══ */}
            <KlarifeedSection />
            <div className="flex items-center gap-3">
              <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
                <Activity className="size-3.5 text-primary" />
              </div>
              <h2 className="text-data font-semibold uppercase tracking-wider text-foreground/80">
                Ecossistema de IAs
              </h2>
              {!isAgentsLoading && agents.length > 0 && (
                <>
                  <div className="h-px flex-1 bg-gradient-to-r from-border/60 to-transparent" />
                  <span className="text-[11px] tabular-nums text-muted-foreground/60">
                    <span className="font-mono">{agents.length}</span> agentes
                  </span>
                </>
              )}
            </div>

            {isAgentsLoading ? (
              <div className="grid gap-4 sm:grid-cols-2">
                <Skeleton className="h-72 w-full rounded-xl" />
                <Skeleton className="h-72 w-full rounded-xl" />
              </div>
            ) : agents.length === 0 ? (
              <div className="rounded-xl border border-dashed border-border/40 p-8 text-center">
                <p className="text-data text-muted-foreground">Nenhum agente disponivel.</p>
              </div>
            ) : (
              <div className="stagger-children grid gap-4 sm:grid-cols-2">
                {agents.map((agent, i) => (
                  <AgentCardComponent key={agent.slug} agent={agent} index={i} />
                ))}
              </div>
            )}
          </section>

          {/* ─── Right: Operational Data ─── */}
          <aside className="space-y-5 lg:col-span-1">
            <div className="flex items-center gap-3">
              <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
                <ArrowUpRight className="size-3.5 text-primary" />
              </div>
              <h2 className="text-data font-semibold uppercase tracking-wider text-foreground/80">
                Seus dados
              </h2>
              <div className="h-px flex-1 bg-gradient-to-r from-border/60 to-transparent" />
            </div>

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

              {/* Gamification */}
              <GamificationSidebar />

              {/* Compact performance card */}
              <Card className="border-border/40">
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <TrendingUp className="size-3.5 text-primary" />
                      <CardTitle className="text-data">Performance</CardTitle>
                    </div>
                    <Button variant="ghost" size="xs" className="gap-1 text-primary hover:text-primary">
                      Ver completo <ArrowRight className="size-3" />
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  {hasKpis ? (
                    <div className="space-y-2.5">
                      {[
                        {
                          label: "Rentabilidade",
                          value: `${data.kpis.totalReturnPct >= 0 ? "+" : ""}${data.kpis.totalReturnPct.toFixed(2)}%`,
                          color: data.kpis.totalReturnPct >= 0 ? "text-profit" : "text-loss",
                        },
                        {
                          label: "vs CDI",
                          value: `${data.kpis.vsCdiMultiple.toFixed(2)}x`,
                          color: undefined,
                        },
                        {
                          label: "Saldo",
                          value: (data.kpis.currentBalanceCents / 100).toLocaleString("pt-BR", {
                            style: "currency",
                            currency: "BRL",
                          }),
                          color: undefined,
                        },
                      ].map((row) => (
                        <div
                          key={row.label}
                          className="flex items-center justify-between border-b border-border/30 pb-2.5 last:border-0 last:pb-0"
                        >
                          <span className="text-data text-muted-foreground/70">{row.label}</span>
                          <span
                            className={cn(
                              "font-mono text-data font-semibold",
                              row.color ?? "text-foreground",
                            )}
                          >
                            {row.value}
                          </span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-data text-muted-foreground/60">
                      Dados de performance serao exibidos quando disponiveis.
                    </p>
                  )}
                </CardContent>
              </Card>
            </div>
          </aside>
        </div>

        {/* ═══ GRADIENT DIVIDER ═══ */}
        <div className="relative py-2">
          <div className="divider-gradient opacity-40" />
          <div className="absolute inset-x-0 top-1/2 -translate-y-1/2">
            <div className="mx-auto h-px w-1/2 bg-gradient-to-r from-transparent via-primary/20 to-transparent blur-sm" />
          </div>
        </div>

        {/* ═══ PERFORMANCE ═══ */}
        <PerformanceDashboard
          data={data}
          period={period}
          isLoading={isLoading}
          error={error}
          isSlowLoad={isSlowLoad}
          onPeriodChange={setPeriod}
          onRetry={reload}
        />

        <div className="divider-dashed opacity-50" />

        {/* ═══ OPERATIONS HISTORY ═══ */}
        <OperationsHistoryTable
          data={history}
          filters={historyFilters}
          isLoading={isHistoryLoading}
          error={historyError}
          onFiltersChange={setHistoryFilters}
          onPageChange={setHistoryPage}
          onRetry={reloadHistory}
        />

        {/* ═══ HUD FOOTER ═══ */}
        <footer className="flex items-center justify-between border-t border-border/20 py-5">
          <span className="font-mono text-[11px] uppercase tracking-[0.2em] text-muted-foreground/40">
            OpenCapital v0.1.0
          </span>
          <div className="flex items-center gap-3">
            <span className="inline-block size-1.5 rounded-full bg-profit/40 animate-pulse-green" />
            <span className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground/40">
              Latency &lt;50ms &bull; Uptime 99.9%
            </span>
          </div>
        </footer>
      </div>
    </main>
  );
}
