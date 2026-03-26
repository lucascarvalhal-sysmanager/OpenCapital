"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  BookOpen,
  Bot,
  Package,
  CheckCircle2,
  ChevronRight,
  Loader2,
  ScrollText,
  Sparkles,
  Star,
  Target,
  TrendingDown,
  TrendingUp,
  Users,
  XCircle,
} from "lucide-react";

import { apiRequest } from "@/lib/api-client";
import { cn } from "@/lib/utils";

/* ---------- Types ---------- */

type MetricValue = {
  current: number;
  previous: number;
  change_pct: number | null;
  series: { date: string; value: number }[];
};

type AlertItem = {
  metric_key: string;
  severity: "warning" | "critical";
  current_value: number;
  threshold_value: number;
  operator: string;
  message: string;
};

type MetricsData = {
  mrr: MetricValue;
  churn: MetricValue;
  active_subscribers: MetricValue;
  dau: MetricValue;
  mau: MetricValue;
  engagement: MetricValue;
  period: string;
  alerts: AlertItem[];
};

type AccuracyAgent = {
  agent_slug: string;
  agent_name: string;
  total_results: number;
  total_with_feedback: number;
  hits: number;
  misses: number;
  accuracy_pct: number | null;
  avg_rating: number | null;
  feedback_rate_pct: number;
  total_calls: number;
  success_calls: number;
  error_calls: number;
  success_rate_pct: number | null;
};

type AccuracyData = {
  agents: AccuracyAgent[];
  summary: {
    total_results: number;
    total_with_feedback: number;
    total_hits: number;
    total_misses: number;
    overall_accuracy_pct: number | null;
    overall_avg_rating: number | null;
    total_calls: number;
    overall_success_rate_pct: number | null;
  };
};

/* ---------- Formatters ---------- */

function fmtCurrency(v: number) {
  return new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(v);
}
function fmtPct(v: number) { return `${v.toFixed(1)}%`; }
function fmtNum(v: number) { return new Intl.NumberFormat("pt-BR").format(v); }

/* ---------- Module Config ---------- */

const MODULES = [
  {
    href: "/admin/education",
    label: "Capital School",
    description: "Aulas ao vivo, videos gravados e biblioteca de materiais",
    icon: BookOpen,
    accent: "from-blue-500/20 to-blue-600/5",
    iconBg: "bg-blue-500/10 text-blue-400",
    tag: "Educacao",
  },
  {
    href: "/admin/agents",
    label: "Registry de Agentes",
    description: "Cadastro e configuracao de agentes de IA consumidos pela plataforma",
    icon: Bot,
    accent: "from-emerald-500/20 to-emerald-600/5",
    iconBg: "bg-emerald-500/10 text-emerald-400",
    tag: "Agentes",
  },
  {
    href: "/admin/audit-logs",
    label: "Audit Logs",
    description: "Registro imutavel de execucoes, decisoes e resultados dos agentes",
    icon: ScrollText,
    accent: "from-amber-500/20 to-amber-600/5",
    iconBg: "bg-amber-500/10 text-amber-400",
    tag: "Auditoria",
  },
  {
    href: "/admin/gamification",
    label: "Gamificacao",
    description: "Missoes diarias, configuracao de ranks e leaderboard semanal",
    icon: Sparkles,
    accent: "from-purple-500/20 to-purple-600/5",
    iconBg: "bg-purple-500/10 text-purple-400",
    tag: "Engajamento",
  },
  {
    href: "/admin/users",
    label: "Gestao de Usuarios",
    description: "Visualize, filtre e gerencie usuarios, roles e status da plataforma",
    icon: Users,
    accent: "from-rose-500/20 to-rose-600/5",
    iconBg: "bg-rose-500/10 text-rose-400",
    tag: "Usuarios",
  },
  {
    href: "/admin/metrics",
    label: "Metricas Detalhadas",
    description: "Graficos de evolucao temporal, filtros por periodo e comparativos",
    icon: BarChart3,
    accent: "from-cyan-500/20 to-cyan-600/5",
    iconBg: "bg-cyan-500/10 text-cyan-400",
    tag: "Analytics",
  },
  {
    href: "/admin/alerts",
    label: "Alertas Criticos",
    description: "Monitore metricas fora dos limites e configure thresholds de alerta",
    icon: AlertTriangle,
    accent: "from-red-500/20 to-red-600/5",
    iconBg: "bg-red-500/10 text-red-400",
    tag: "Alertas",
  },
  {
    href: "/admin/signals-futures",
    label: "Sinais Futuros",
    description: "Sinais day trade em tempo real para WIN e WDO com validacao de performance",
    icon: Target,
    accent: "from-orange-500/20 to-orange-600/5",
    iconBg: "bg-orange-500/10 text-orange-400",
    tag: "Day Trade",
  },
  {
    href: "/admin/signals-live",
    label: "Signals Live",
    description: "Sinais em tempo real e validacao de performance para todos os ativos",
    icon: BarChart3,
    accent: "from-indigo-500/20 to-indigo-600/5",
    iconBg: "bg-indigo-500/10 text-indigo-400",
    tag: "Signals",
  },
  {
    href: "/admin/products",
    label: "Produtos",
    description: "Cadastro e gestao de produtos disponiveis para venda no checkout",
    icon: Package,
    accent: "from-teal-500/20 to-teal-600/5",
    iconBg: "bg-teal-500/10 text-teal-400",
    tag: "Catalogo",
  },
] as const;

const METRIC_CARDS = [
  { key: "mrr" as const, label: "MRR", format: fmtCurrency, invertTrend: false },
  { key: "active_subscribers" as const, label: "Assinantes", format: fmtNum, invertTrend: false },
  { key: "churn" as const, label: "Churn", format: fmtPct, invertTrend: true },
  { key: "engagement" as const, label: "DAU/MAU", format: fmtPct, invertTrend: false },
] as const;

/* ---------- Sparkline ---------- */

function Sparkline({ data, good }: { data: { value: number }[]; good: boolean }) {
  if (data.length < 2) return null;
  const values = data.map((d) => d.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const w = 80;
  const h = 28;
  const points = values
    .map((v, i) => `${(i / (values.length - 1)) * w},${h - ((v - min) / range) * h}`)
    .join(" ");

  return (
    <svg width={w} height={h} className="shrink-0 opacity-60" viewBox={`0 0 ${w} ${h}`}>
      <polyline
        points={points}
        fill="none"
        stroke={good ? "var(--color-profit)" : "var(--color-loss)"}
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

/* ---------- Page ---------- */

export default function AdminPage() {
  const [metrics, setMetrics] = useState<MetricsData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [accuracy, setAccuracy] = useState<AccuracyData | null>(null);
  const [accuracyLoading, setAccuracyLoading] = useState(true);

  const loadMetrics = useCallback(async () => {
    try {
      const data = await apiRequest<MetricsData>("/api/v1/admin/metrics?period=30d");
      setMetrics(data);
    } catch {
      // Silently fail — metrics are supplementary here
    } finally {
      setIsLoading(false);
    }
  }, []);

  const loadAccuracy = useCallback(async () => {
    try {
      const data = await apiRequest<AccuracyData>("/api/v1/admin/audit-logs/accuracy");
      setAccuracy(data);
    } catch {
      // Silently fail
    } finally {
      setAccuracyLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadMetrics();
    void loadAccuracy();
  }, [loadMetrics, loadAccuracy]);

  return (
    <main className="relative min-h-[calc(100vh-3.5rem)] overflow-hidden">
      {/* Background texture */}
      <div className="pointer-events-none absolute inset-0 texture-dot-grid opacity-40" />
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-primary/[0.03] via-transparent to-transparent" />

      <div className="relative mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* ─── Header ─── */}
        <div className="stagger-children mb-10">
          <p className="text-overline uppercase tracking-[0.2em] text-primary/70">
            Painel Administrativo
          </p>
          <h1 className="mt-2 text-h1 font-bold tracking-tight">
            Centro de <span className="bg-gradient-to-r from-primary to-mint-glow bg-clip-text text-transparent">Controle</span>
          </h1>
          <p className="mt-1 max-w-lg text-data text-muted-foreground">
            Visao geral da plataforma. Gerencie modulos, acompanhe metricas e mantenha a operacao saudavel.
          </p>
        </div>

        {/* ─── Metrics Strip ─── */}
        <section className="mb-10 animate-capital-reveal" style={{ animationDelay: "200ms" }}>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Activity className="size-4 text-primary/60" />
              <h2 className="text-caption font-semibold uppercase tracking-wider text-muted-foreground">
                Metricas · 30 dias
              </h2>
            </div>
            <div className="flex items-center gap-3">
              {(metrics?.alerts?.length ?? 0) > 0 && (
                <Link
                  href="/admin/alerts"
                  className="flex items-center gap-1 rounded-full bg-red-500/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-red-400 transition-colors hover:bg-red-500/20"
                >
                  <AlertTriangle className="size-3" />
                  {metrics!.alerts.length} alerta{metrics!.alerts.length > 1 ? "s" : ""}
                </Link>
              )}
              <Link
                href="/admin/metrics"
                className="group flex items-center gap-1 text-caption text-primary/70 transition-colors hover:text-primary"
              >
                Ver detalhes
                <ChevronRight className="size-3 transition-transform group-hover:translate-x-0.5" />
              </Link>
            </div>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-3 lg:grid-cols-4">
            {METRIC_CARDS.map((cfg) => {
              const metric = metrics?.[cfg.key];
              const changePct = metric?.change_pct ?? 0;
              const isGood = cfg.invertTrend ? changePct <= 0 : changePct >= 0;

              return (
                <div
                  key={cfg.key}
                  className="group relative overflow-hidden rounded-xl border border-border/50 bg-card/60 p-4 backdrop-blur-sm transition-all duration-300 hover:border-border-hover hover:bg-card/80"
                >
                  {/* Subtle glow on hover */}
                  <div className="pointer-events-none absolute -inset-px rounded-xl opacity-0 transition-opacity duration-500 group-hover:opacity-100" style={{ background: "radial-gradient(200px circle at var(--mouse-x, 50%) var(--mouse-y, 50%), rgba(28,124,84,0.06), transparent 70%)" }} />

                  <p className="text-caption font-medium text-muted-foreground">{cfg.label}</p>

                  {isLoading ? (
                    <div className="mt-2 flex items-end justify-between">
                      <div className="h-7 w-24 animate-pulse rounded bg-muted/50" />
                      <div className="h-5 w-14 animate-pulse rounded bg-muted/50" />
                    </div>
                  ) : metric ? (
                    <div className="mt-1.5 flex items-end justify-between gap-2">
                      <div>
                        <p className="text-price font-bold tabular-nums tracking-tight">
                          {cfg.format(metric.current)}
                        </p>
                        <div className="mt-0.5 flex items-center gap-1">
                          {isGood ? (
                            <TrendingUp className="size-3 text-profit" />
                          ) : (
                            <TrendingDown className="size-3 text-loss" />
                          )}
                          <span className={cn("text-mono-sm font-medium tabular-nums", isGood ? "text-profit" : "text-loss")}>
                            {changePct > 0 ? "+" : ""}{changePct.toFixed(1)}%
                          </span>
                        </div>
                      </div>
                      <Sparkline data={metric.series.slice(-14)} good={isGood} />
                    </div>
                  ) : (
                    <p className="mt-2 text-caption text-muted-foreground/50">—</p>
                  )}
                </div>
              );
            })}
          </div>
        </section>

        {/* ─── Divider ─── */}
        <div className="divider-gradient mb-10 opacity-30" />

        {/* ─── Agent Accuracy ─── */}
        <section className="mb-10 animate-capital-reveal" style={{ animationDelay: "300ms" }}>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Target className="size-4 text-primary/60" />
              <h2 className="text-caption font-semibold uppercase tracking-wider text-muted-foreground">
                Assertividade dos Agentes
              </h2>
            </div>
            <Link
              href="/admin/audit-logs"
              className="group flex items-center gap-1 text-caption text-primary/70 transition-colors hover:text-primary"
            >
              Audit Logs
              <ChevronRight className="size-3 transition-transform group-hover:translate-x-0.5" />
            </Link>
          </div>

          {/* Summary cards */}
          <div className="mt-3 grid grid-cols-2 gap-3 lg:grid-cols-4">
            <AccuracySummaryCard
              label="Taxa de Sucesso"
              value={accuracy?.summary.overall_success_rate_pct}
              format={fmtPct}
              isLoading={accuracyLoading}
              icon={<CheckCircle2 className="size-3.5" />}
              color="emerald"
            />
            <AccuracySummaryCard
              label="Assertividade"
              value={accuracy?.summary.overall_accuracy_pct}
              format={fmtPct}
              isLoading={accuracyLoading}
              icon={<Target className="size-3.5" />}
              color="primary"
              subtitle={accuracy ? `${fmtNum(accuracy.summary.total_hits)} hits / ${fmtNum(accuracy.summary.total_hits + accuracy.summary.total_misses)} avaliados` : undefined}
            />
            <AccuracySummaryCard
              label="Avaliacao Media"
              value={accuracy?.summary.overall_avg_rating}
              format={(v) => `${v.toFixed(1)} / 5`}
              isLoading={accuracyLoading}
              icon={<Star className="size-3.5" />}
              color="amber"
            />
            <AccuracySummaryCard
              label="Total de Chamadas"
              value={accuracy?.summary.total_calls}
              format={fmtNum}
              isLoading={accuracyLoading}
              icon={<Bot className="size-3.5" />}
              color="cyan"
            />
          </div>

          {/* Per-agent breakdown */}
          {accuracyLoading ? (
            <div className="mt-4 flex items-center justify-center py-6">
              <Loader2 className="size-4 animate-spin text-muted-foreground/40" />
            </div>
          ) : accuracy && accuracy.agents.length > 0 ? (
            <div className="mt-4 space-y-2">
              {accuracy.agents.map((agent) => (
                <AgentAccuracyRow key={agent.agent_slug} agent={agent} />
              ))}
            </div>
          ) : null}
        </section>

        {/* ─── Divider ─── */}
        <div className="divider-gradient mb-10 opacity-30" />

        {/* ─── Module Grid ─── */}
        <section>
          <div className="mb-4 flex items-center gap-2">
            <Users className="size-4 text-primary/60" />
            <h2 className="text-caption font-semibold uppercase tracking-wider text-muted-foreground">
              Modulos
            </h2>
          </div>

          <div className="stagger-children grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {MODULES.map((mod) => (
              <Link
                key={mod.href}
                href={mod.href}
                className="group relative overflow-hidden rounded-xl border border-border/40 bg-card/40 backdrop-blur-sm transition-all duration-300 hover:border-primary/20 hover:bg-card/70 hover:shadow-glow"
              >
                {/* Gradient accent on top */}
                <div className={cn("absolute inset-x-0 top-0 h-px bg-gradient-to-r opacity-0 transition-opacity duration-500 group-hover:opacity-100", mod.accent)} />

                <div className="p-5">
                  <div className="flex items-start justify-between">
                    <div className={cn("flex size-10 items-center justify-center rounded-lg transition-transform duration-300 group-hover:scale-110", mod.iconBg)}>
                      <mod.icon className="size-5" />
                    </div>
                    <span className="rounded-full border border-border/30 bg-muted/30 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider text-muted-foreground/60">
                      {mod.tag}
                    </span>
                  </div>

                  <h3 className="mt-4 text-data font-semibold text-foreground transition-colors group-hover:text-primary">
                    {mod.label}
                  </h3>
                  <p className="mt-1 text-caption leading-relaxed text-muted-foreground/70">
                    {mod.description}
                  </p>

                  <div className="mt-4 flex items-center gap-1 text-caption font-medium text-primary/50 transition-colors group-hover:text-primary">
                    Acessar
                    <ChevronRight className="size-3 transition-transform group-hover:translate-x-1" />
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </section>

        {/* ─── Footer ─── */}
        <div className="mt-12 flex items-center justify-center gap-2 text-caption text-muted-foreground/30">
          <div className="size-1 rounded-full bg-primary/20" />
          <span className="font-mono text-[10px] uppercase tracking-[0.3em]">OpenCapital Admin v1</span>
          <div className="size-1 rounded-full bg-primary/20" />
        </div>
      </div>
    </main>
  );
}

/* ---------- Accuracy Components ---------- */

const COLOR_MAP: Record<string, string> = {
  emerald: "border-emerald-500/30 text-emerald-400",
  primary: "border-primary/30 text-primary",
  amber: "border-amber-500/30 text-amber-400",
  cyan: "border-cyan-500/30 text-cyan-400",
};

function AccuracySummaryCard({
  label,
  value,
  format,
  isLoading,
  icon,
  color,
  subtitle,
}: {
  label: string;
  value: number | null | undefined;
  format: (v: number) => string;
  isLoading: boolean;
  icon: React.ReactNode;
  color: string;
  subtitle?: string;
}) {
  const colors = COLOR_MAP[color] ?? COLOR_MAP.primary;
  return (
    <div className={cn(
      "group relative overflow-hidden rounded-xl border border-border/50 bg-card/60 p-4 backdrop-blur-sm transition-all duration-300 hover:border-border-hover hover:bg-card/80",
    )}>
      <div className="flex items-center gap-1.5">
        <span className={cn("opacity-60", colors.split(" ")[1])}>{icon}</span>
        <p className="text-caption font-medium text-muted-foreground">{label}</p>
      </div>

      {isLoading ? (
        <div className="mt-2 h-7 w-20 animate-pulse rounded bg-muted/50" />
      ) : value != null ? (
        <>
          <p className="mt-1.5 text-price font-bold tabular-nums tracking-tight">
            {format(value)}
          </p>
          {subtitle && (
            <p className="mt-0.5 text-[10px] text-muted-foreground/50">{subtitle}</p>
          )}
        </>
      ) : (
        <p className="mt-2 text-caption text-muted-foreground/50">—</p>
      )}
    </div>
  );
}

function AgentAccuracyRow({ agent }: { agent: AccuracyAgent }) {
  const totalEvaluated = agent.hits + agent.misses;
  const hasAccuracy = totalEvaluated > 0;

  return (
    <div className="group flex items-center gap-4 rounded-lg border border-border/30 bg-card/40 px-4 py-3 transition-colors hover:border-border/50 hover:bg-card/60">
      {/* Agent name */}
      <div className="min-w-0 flex-1">
        <p className="truncate text-data font-medium text-foreground">
          {agent.agent_name || agent.agent_slug}
        </p>
        <p className="text-[10px] text-muted-foreground/40">{agent.agent_slug}</p>
      </div>

      {/* Calls */}
      <div className="hidden text-right sm:block">
        <p className="text-mono-sm tabular-nums text-muted-foreground">
          {fmtNum(agent.total_calls)}
        </p>
        <p className="text-[10px] text-muted-foreground/40">chamadas</p>
      </div>

      {/* Success rate bar */}
      <div className="hidden w-28 md:block">
        {agent.success_rate_pct != null ? (
          <div>
            <div className="flex justify-between text-[10px]">
              <span className="text-emerald-400">{agent.success_rate_pct.toFixed(0)}%</span>
              <span className="text-muted-foreground/40">sucesso</span>
            </div>
            <div className="mt-0.5 flex h-1 overflow-hidden rounded-full bg-muted/30">
              <div
                className="h-full bg-emerald-500/70"
                style={{ width: `${agent.success_rate_pct}%` }}
              />
              <div
                className="h-full bg-red-500/70"
                style={{ width: `${100 - agent.success_rate_pct}%` }}
              />
            </div>
          </div>
        ) : (
          <span className="text-[10px] text-muted-foreground/30">—</span>
        )}
      </div>

      {/* Accuracy (hits/misses) */}
      <div className="w-20 text-right">
        {hasAccuracy ? (
          <div className="flex items-center justify-end gap-1.5">
            <div className="flex items-center gap-0.5">
              <CheckCircle2 className="size-3 text-emerald-400" />
              <span className="text-mono-sm tabular-nums text-emerald-400">{agent.hits}</span>
            </div>
            <span className="text-muted-foreground/20">/</span>
            <div className="flex items-center gap-0.5">
              <XCircle className="size-3 text-red-400" />
              <span className="text-mono-sm tabular-nums text-red-400">{agent.misses}</span>
            </div>
          </div>
        ) : (
          <span className="text-[10px] text-muted-foreground/30">sem feedback</span>
        )}
      </div>

      {/* Rating */}
      <div className="w-14 text-right">
        {agent.avg_rating != null ? (
          <div className="flex items-center justify-end gap-1">
            <Star className="size-3 fill-amber-400 text-amber-400" />
            <span className="text-mono-sm tabular-nums text-foreground/70">
              {agent.avg_rating.toFixed(1)}
            </span>
          </div>
        ) : (
          <span className="text-[10px] text-muted-foreground/30">—</span>
        )}
      </div>
    </div>
  );
}
