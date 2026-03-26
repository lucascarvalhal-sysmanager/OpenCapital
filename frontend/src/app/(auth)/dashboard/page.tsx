"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  ArrowUpRight,
  ChevronRight,
  Clock,
  Crosshair,
  Flame,
  Shield,
  TrendingUp,
} from "lucide-react";

import { AgentAccuracyCard } from "@/components/dashboard/AgentAccuracyCard";
import { DataUpdateStatus } from "@/components/dashboard/DataUpdateStatus";
import { KlarifeedSection } from "@/components/dashboard/KlarifeedSection";
import { OperationsHistoryTable } from "@/components/dashboard/OperationsHistoryTable";
import { PerformanceDashboard } from "@/components/dashboard/PerformanceDashboard";
import { GamificationSidebar } from "@/components/gamification/GamificationSidebar";
import { Skeleton } from "@/components/ui/skeleton";
import { useDashboard } from "@/hooks/use-dashboard";
import { useProfile } from "@/hooks/use-profile";
import { useAuthStore } from "@/stores/auth-store";
import { apiRequest } from "@/lib/api-client";
import type { AgentCatalogEntry, AgentFromAPI } from "@/lib/agent-catalog";
import { mergeWithVisual } from "@/lib/agent-catalog";
import {
  formatExperienceYears,
  formatInvestmentMode,
  formatInvestmentProfile,
  formatMarketKnowledge,
  formatRiskTolerance,
  getTraderLevelConfig,
} from "@/lib/profile";
import { cn } from "@/lib/utils";

/* ─── Agent Card ─── */

function AgentCardComponent({
  agent,
  index,
}: {
  agent: AgentCatalogEntry;
  index: number;
}) {
  const Icon = agent.Icon;
  const colors = agent.colorClasses;

  return (
    <Link
      href={agent.redirectTo ?? `/agents/${agent.slug}`}
      className="group"
      style={{ animationDelay: `${index * 80}ms` }}
    >
      <div className="relative h-full overflow-hidden rounded-xl border border-border/40 bg-card transition-all duration-300 hover:border-primary/20">
        {/* Top gradient accent line — uses agent's own color */}
        <div
          className={cn(
            "absolute inset-x-0 top-0 h-[2px] opacity-60 transition-opacity group-hover:opacity-100",
            colors.text.replace("text-", "bg-"),
          )}
        />

        <div className="p-5">
          {/* Header row */}
          <div className="flex items-start justify-between">
            {agent.slug === "print-and-trade" ? (
              <img src="/icons/print-and-trade/logo.svg" alt="Print & Trade" className="size-10 object-contain drop-shadow-sm" />
            ) : (
              <div
                className={cn(
                  "flex size-10 items-center justify-center rounded-lg border border-border/30",
                  colors.bg,
                )}
              >
                <Icon className={cn("size-4.5", colors.text)} />
              </div>
            )}
            <span className="flex items-center gap-1.5 rounded-md bg-profit/8 px-2 py-0.5 text-[9px] font-bold uppercase tracking-wider text-profit/60">
              <span className="inline-block size-1 rounded-full bg-profit animate-pulse-green" />
              Ativo
            </span>
          </div>

          {/* Title + tagline */}
          <div className="mt-4">
            <h3
              className="text-[15px] font-semibold tracking-tight text-foreground/85"
            >
              {agent.name}
            </h3>
            <p className={cn("mt-0.5 text-[12px] font-medium", colors.text)}>
              {agent.tagline}
            </p>
          </div>

          {/* Description */}
          <p className="mt-3 text-[12px] leading-relaxed text-muted-foreground/60">
            {agent.description}
          </p>

          {/* Features */}
          <ul className="mt-3 space-y-1">
            {agent.features.map((feature) => (
              <li
                key={feature}
                className="flex items-start gap-2 text-[11px] text-muted-foreground/50"
              >
                <span
                  className={cn(
                    "mt-[6px] inline-block size-1 shrink-0 rounded-full",
                    colors.text.replace("text-", "bg-"),
                  )}
                />
                {feature}
              </li>
            ))}
          </ul>

          {/* CTA */}
          <div className="mt-4 flex items-center justify-between rounded-lg border border-border/30 bg-background px-4 py-2.5 text-[12px] font-medium text-foreground/70 transition-all group-hover:border-primary/20 group-hover:text-foreground/90">
            {agent.ctaText}
            <ChevronRight className="size-3.5 text-muted-foreground/25 transition-transform group-hover:translate-x-1 group-hover:text-primary/50" />
          </div>
        </div>
      </div>
    </Link>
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
        {/* ═══ MAIN GRID ═══ */}
        <div className="grid gap-8 lg:grid-cols-3">
          {/* ─── Left: Klarifeed + Agents ─── */}
          <section className="space-y-8 lg:col-span-2">
            <KlarifeedSection />

            {/* Agents section header */}
            <div className="flex items-center gap-3">
              <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
                <Activity className="size-3.5 text-primary" />
              </div>
              <h2
                className="text-[15px] tracking-tight text-foreground/80"
              >
                Ecossistema de IAs
              </h2>
              {!isAgentsLoading && agents.length > 0 && (
                <>
                  <div className="h-px flex-1 bg-gradient-to-r from-border/15 to-transparent" />
                  <span className="font-mono text-[10px] text-muted-foreground/40">
                    {agents.length} agentes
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
              <div className="rounded-xl border border-dashed border-border/15 p-8 text-center">
                <p className="text-[12px] text-muted-foreground/50">
                  Nenhum agente disponivel.
                </p>
              </div>
            ) : (
              <div className="stagger-children grid gap-4 sm:grid-cols-2">
                {agents.map((agent, i) => (
                  <AgentCardComponent
                    key={agent.slug}
                    agent={agent}
                    index={i}
                  />
                ))}
              </div>
            )}
          </section>

          {/* ─── Right: Sidebar ─── */}
          <aside className="space-y-5 lg:col-span-1">
            <div className="flex items-center gap-3">
              <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
                <ArrowUpRight className="size-3.5 text-primary" />
              </div>
              <h2
                className="text-[15px] tracking-tight text-foreground/80"
              >
                Seus dados
              </h2>
              <div className="h-px flex-1 bg-gradient-to-r from-border/15 to-transparent" />
            </div>

            <div className="stagger-children space-y-4">
              {/* User profile card */}
              <div className="relative overflow-hidden rounded-xl border border-border/40 bg-card">
                <div className="pointer-events-none absolute inset-0 bg-gradient-to-br from-primary/[0.04] via-transparent to-transparent" />

                {/* Header: avatar + name + level badge */}
                <div className="relative flex items-center gap-4 p-4 pb-3">
                  <div className="relative shrink-0">
                    <div className="absolute -inset-0.5 rounded-full bg-gradient-to-br from-primary/20 to-primary/5 blur-sm" />
                    <div className="relative flex size-11 items-center justify-center rounded-full border border-primary/20 bg-gradient-to-br from-primary/20 to-primary/5 text-[16px] font-bold text-foreground/80">
                      {displayName.charAt(0).toUpperCase()}
                    </div>
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-[9px] font-bold uppercase tracking-[0.2em] text-muted-foreground/50">
                      Bem-vindo de volta
                    </p>
                    <p className="truncate text-[16px] font-semibold tracking-tight text-foreground/85 capitalize">
                      {displayName}
                    </p>
                  </div>
                  {profile?.traderLevel && (() => {
                    const lvl = getTraderLevelConfig(profile.traderLevel);
                    return (
                      <span className={cn(
                        "rounded-md border px-2 py-0.5 text-[9px] font-bold uppercase tracking-wider",
                        lvl.color, lvl.bg, lvl.border,
                      )}>
                        {lvl.label}
                      </span>
                    );
                  })()}
                </div>

                {/* Assessment traits */}
                {profile?.assessmentCompleted && (
                  <div className="relative border-t border-border/20 px-4 py-3">
                    <div className="grid grid-cols-2 gap-x-3 gap-y-2.5">
                      <div className="flex items-center gap-2">
                        <TrendingUp className="size-3 shrink-0 text-primary/40" />
                        <div className="min-w-0">
                          <p className="text-[8px] font-semibold uppercase tracking-wider text-muted-foreground/40">Perfil</p>
                          <p className="truncate text-[11px] font-medium text-foreground/70">
                            {formatInvestmentProfile(profile.investmentProfile)}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Clock className="size-3 shrink-0 text-primary/40" />
                        <div className="min-w-0">
                          <p className="text-[8px] font-semibold uppercase tracking-wider text-muted-foreground/40">Horizonte</p>
                          <p className="truncate text-[11px] font-medium text-foreground/70">
                            {formatInvestmentMode(profile.investmentMode)}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Shield className="size-3 shrink-0 text-primary/40" />
                        <div className="min-w-0">
                          <p className="text-[8px] font-semibold uppercase tracking-wider text-muted-foreground/40">Risco</p>
                          <p className="truncate text-[11px] font-medium text-foreground/70">
                            {formatRiskTolerance(profile.riskToleranceLevel)}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Crosshair className="size-3 shrink-0 text-primary/40" />
                        <div className="min-w-0">
                          <p className="text-[8px] font-semibold uppercase tracking-wider text-muted-foreground/40">Mercado</p>
                          <p className="truncate text-[11px] font-medium text-foreground/70">
                            {formatMarketKnowledge(profile.marketKnowledge)}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Flame className="size-3 shrink-0 text-primary/40" />
                        <div className="min-w-0">
                          <p className="text-[8px] font-semibold uppercase tracking-wider text-muted-foreground/40">Experiencia</p>
                          <p className="truncate text-[11px] font-medium text-foreground/70">
                            {formatExperienceYears(profile.experienceYears)}
                          </p>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              <DataUpdateStatus
                lastDataUpdateAt={accuracyStatus?.lastDataUpdateAt ?? null}
                staleData={accuracyStatus?.staleData ?? false}
                staleThresholdHours={accuracyStatus?.staleThresholdHours ?? 24}
                lastPluggySyncAt={data?.lastPluggySyncAt ?? null}
                isLoading={isAccuracyLoading}
                error={accuracyError ? "Falha ao carregar status" : null}
              />

              <AgentAccuracyCard
                data={accuracyStatus}
                isLoading={isAccuracyLoading}
                error={accuracyError}
                onRetry={reloadAccuracyStatus}
              />

              <GamificationSidebar />
            </div>
          </aside>
        </div>

        {/* ═══ PERFORMANCE (hidden when no data) ═══ */}
        {(isLoading || hasKpis) && (
          <>
            <div className="space-y-[3px]">
              <div className="h-px bg-primary/10" />
              <div className="h-px bg-border/8" />
            </div>

            <PerformanceDashboard
              data={data}
              period={period}
              isLoading={isLoading}
              error={error}
              isSlowLoad={isSlowLoad}
              onPeriodChange={setPeriod}
              onRetry={reload}
            />
          </>
        )}

        {/* ═══ OPERATIONS HISTORY (hidden when no data) ═══ */}
        {(isHistoryLoading || (history && !history.emptyState)) && (
          <>
            <div className="mx-auto h-px w-16 bg-gradient-to-r from-transparent via-border/15 to-transparent" />

            <OperationsHistoryTable
              data={history}
              filters={historyFilters}
              isLoading={isHistoryLoading}
              error={historyError}
              onFiltersChange={setHistoryFilters}
              onPageChange={setHistoryPage}
              onRetry={reloadHistory}
            />
          </>
        )}

        {/* ═══ FOOTER ═══ */}
        <footer className="flex items-center justify-between border-t border-border/8 py-5">
          <span className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground/15">
            OpenCapital v0.1.0
          </span>
          <div className="flex items-center gap-2.5">
            <span className="inline-block size-1 rounded-full bg-profit/30 animate-pulse-green" />
            <span className="font-mono text-[10px] text-muted-foreground/15">
              &lt;50ms &bull; 99.9%
            </span>
          </div>
        </footer>
      </div>
    </main>
  );
}
