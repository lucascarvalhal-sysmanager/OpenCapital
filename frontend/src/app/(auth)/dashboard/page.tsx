"use client";

import {
  ArrowRight,
  BarChart3,
  Brain,
  Briefcase,
  ChevronRight,
  Newspaper,
  Sunset,
} from "lucide-react";

import { AgentAccuracyCard } from "@/components/dashboard/AgentAccuracyCard";
import { DataUpdateStatus } from "@/components/dashboard/DataUpdateStatus";
import { OperationsHistoryTable } from "@/components/dashboard/OperationsHistoryTable";
import { PerformanceDashboard } from "@/components/dashboard/PerformanceDashboard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useDashboard } from "@/hooks/use-dashboard";
import { useAuthStore } from "@/stores/auth-store";
import { cn } from "@/lib/utils";

type AgentCard = {
  id: string;
  name: string;
  tagline: string;
  taglineColor: string;
  description: string;
  features: string[];
  cta: string;
  icon: React.ComponentType<{ className?: string }>;
  iconBg: string;
  iconColor: string;
  status: "active" | "soon";
};

const AGENTS: AgentCard[] = [
  {
    id: "news",
    name: "News IA",
    tagline: "Inteligencia de mercado em tempo real",
    taglineColor: "text-profit",
    description:
      "Monitora centenas de fontes e entrega um briefing estrategico personalizado.",
    features: [
      "Top 10 noticias que movem o mercado",
      "Impacto nos seus ativos monitorados",
      "Sentimento macro: risco ON ou OFF?",
      "Alertas de eventos com volatilidade",
    ],
    cta: "Pedir briefing do dia",
    icon: Newspaper,
    iconBg: "bg-profit/10",
    iconColor: "text-profit",
    status: "active",
  },
  {
    id: "chart",
    name: "Chart IA",
    tagline: "Analise tecnica profissional em segundos",
    taglineColor: "text-info",
    description:
      "Envie um grafico e receba analise tecnica com recomendacao de entrada, alvo e stop.",
    features: [
      "Padroes: IHC, OCO, triangulos, flags",
      "Suportes e resistencias chave",
      "Recomendacao BUY / SELL / NEUTRO",
      "Sugestao de alvo e stop",
    ],
    cta: "Analisar um grafico",
    icon: BarChart3,
    iconBg: "bg-info/10",
    iconColor: "text-info",
    status: "active",
  },
  {
    id: "closing",
    name: "Closing IA",
    tagline: "O fechamento que voce precisa ouvir",
    taglineColor: "text-caution",
    description:
      "Analise consolidada do dia — o que aconteceu, por que, e o que esperar amanha.",
    features: [
      "Resumo dos principais movimentos",
      "Analise de volume e fluxo",
      "Projecao para o proximo pregao",
      "Destaque de oportunidades",
    ],
    cta: "Ver fechamento de hoje",
    icon: Sunset,
    iconBg: "bg-caution/10",
    iconColor: "text-caution",
    status: "active",
  },
  {
    id: "portfolio",
    name: "Portfolio IA",
    tagline: "Sua carteira sob o microscopio da IA",
    taglineColor: "text-primary",
    description:
      "Diagnostico completo de alocacao, risco e oportunidades de melhoria.",
    features: [
      "Diversificacao e concentracao",
      "Exposicao setorial e por ativo",
      "Risco vs retorno esperado",
      "Sugestoes de rebalanceamento",
    ],
    cta: "Diagnosticar carteira",
    icon: Briefcase,
    iconBg: "bg-primary/10",
    iconColor: "text-primary",
    status: "active",
  },
];

function AgentCardComponent({ agent }: { agent: AgentCard }) {
  return (
    <Card className="group border border-border transition-all hover:border-border-hover hover:shadow-glow">
      <CardHeader className="space-y-2">
        <div className="flex items-center justify-between">
          <div className={cn("flex size-10 items-center justify-center rounded-xl", agent.iconBg)}>
            <agent.icon className={cn("size-5", agent.iconColor)} />
          </div>
          <Badge
            variant="outline"
            className={cn(
              "text-caption",
              agent.status === "active"
                ? "border-profit/30 text-profit"
                : "border-muted-foreground/30 text-muted-foreground"
            )}
          >
            <span
              className={cn(
                "mr-1.5 inline-block size-1.5 rounded-full",
                agent.status === "active" ? "bg-profit" : "bg-muted-foreground"
              )}
            />
            {agent.status === "active" ? "ATIVO" : "EM BREVE"}
          </Badge>
        </div>
        <div>
          <CardTitle className="text-base font-bold">{agent.name}</CardTitle>
          <p className={cn("text-data font-medium", agent.taglineColor)}>{agent.tagline}</p>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-data text-muted-foreground">{agent.description}</p>

        <ul className="space-y-1.5">
          {agent.features.map((feature) => (
            <li key={feature} className="flex items-start gap-2 text-data text-muted-foreground">
              <span className={cn("mt-1.5 inline-block size-1.5 shrink-0 rounded-full", agent.iconColor.replace("text-", "bg-"))} />
              {feature}
            </li>
          ))}
        </ul>

        <button
          type="button"
          className={cn(
            "flex w-full items-center justify-between rounded-lg border border-border px-4 py-2.5 text-data font-medium text-foreground transition-colors hover:bg-muted/50"
          )}
        >
          {agent.cta}
          <ChevronRight className="size-4 text-muted-foreground transition-transform group-hover:translate-x-0.5" />
        </button>
      </CardContent>
    </Card>
  );
}

export default function DashboardPage() {
  const email = useAuthStore((s) => s.email);
  const displayName = email?.split("@")[0] ?? "Trader";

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
              <span className="text-data text-muted-foreground">
                <span className="font-mono">{AGENTS.length}</span> ferramentas disponiveis
              </span>
            </div>

            <div className="stagger-children grid gap-4 sm:grid-cols-2">
              {AGENTS.map((agent) => (
                <AgentCardComponent key={agent.id} agent={agent} />
              ))}
            </div>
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
