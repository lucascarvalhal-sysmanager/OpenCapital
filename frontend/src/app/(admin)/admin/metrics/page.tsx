"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, BarChart3, Info, Loader2, TrendingDown, TrendingUp } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { AdminPageShell } from "@/components/admin/admin-page-shell";
import { apiRequest } from "@/lib/api-client";
import { cn } from "@/lib/utils";

/* ---------- Types ---------- */

type TimeSeriesPoint = {
  date: string;
  value: number;
};

type MetricValue = {
  current: number;
  previous: number;
  change_pct: number | null;
  series: TimeSeriesPoint[];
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

/* ---------- Constants ---------- */

const PERIODS = [
  { value: "7d", label: "7 dias" },
  { value: "30d", label: "30 dias" },
  { value: "90d", label: "90 dias" },
  { value: "ytd", label: "Ano" },
] as const;

const METRIC_CONFIGS = [
  {
    key: "mrr" as const, label: "MRR", format: formatCurrency, suffix: "", alertKeys: ["mrr_change"],
    tooltip: "Monthly Recurring Revenue — receita mensal recorrente. Calculado como: numero de assinantes ativos × R$299 (valor da assinatura).",
  },
  {
    key: "churn" as const, label: "Churn", format: formatPercent, suffix: "%", alertKeys: ["churn"],
    tooltip: "Taxa de cancelamento. Calculado como: usuarios ativos no inicio do periodo que cancelaram ÷ total de ativos no inicio do periodo × 100.",
  },
  {
    key: "active_subscribers" as const, label: "Assinantes Ativos", format: formatNumber, suffix: "", alertKeys: ["subscribers_change"],
    tooltip: "Total de usuarios com assinatura ativa (subscription_status = active) na plataforma.",
  },
  {
    key: "dau" as const, label: "DAU", format: formatNumber, suffix: "", alertKeys: [],
    tooltip: "Daily Active Users — usuarios unicos que geraram XP hoje. Usado como proxy de atividade diaria na plataforma.",
  },
  {
    key: "mau" as const, label: "MAU", format: formatNumber, suffix: "", alertKeys: [],
    tooltip: "Monthly Active Users — usuarios unicos que geraram XP nos ultimos 30 dias.",
  },
  {
    key: "engagement" as const, label: "Engajamento (DAU/MAU)", format: formatPercent, suffix: "%", alertKeys: ["engagement"],
    tooltip: "Ratio DAU/MAU — mede a frequencia de uso. Calculado como: DAU ÷ MAU × 100. Valores acima de 40% indicam boa retencao.",
  },
] as const;

/* ---------- Formatters ---------- */

function formatCurrency(value: number): string {
  return new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(value);
}

function formatPercent(value: number): string {
  return `${value.toFixed(1)}%`;
}

function formatNumber(value: number): string {
  return new Intl.NumberFormat("pt-BR").format(value);
}

function formatShortDate(dateStr: string): string {
  const d = new Date(dateStr + "T00:00:00");
  return `${String(d.getDate()).padStart(2, "0")}/${String(d.getMonth() + 1).padStart(2, "0")}`;
}

/* ---------- Skeleton ---------- */

function MetricCardSkeleton() {
  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="h-4 w-24 animate-pulse rounded bg-muted" />
      </CardHeader>
      <CardContent>
        <div className="h-8 w-32 animate-pulse rounded bg-muted" />
        <div className="mt-2 h-3 w-20 animate-pulse rounded bg-muted" />
      </CardContent>
    </Card>
  );
}

/* ---------- Component ---------- */

export default function AdminMetricsPage() {
  const [metrics, setMetrics] = useState<MetricsData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [period, setPeriod] = useState("30d");

  const loadMetrics = useCallback(async (p: string) => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await apiRequest<MetricsData>(`/api/v1/admin/metrics?period=${p}`);
      setMetrics(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar metricas");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadMetrics(period);
  }, [loadMetrics, period]);

  function handlePeriodChange(p: string) {
    setPeriod(p);
  }

  const criticalAlerts = metrics?.alerts?.filter((a) => a.severity === "critical") ?? [];
  const warningAlerts = metrics?.alerts?.filter((a) => a.severity === "warning") ?? [];
  const allAlerts = metrics?.alerts ?? [];

  return (
    <AdminPageShell
      overline="Analytics"
      title="Metricas de"
      titleAccent="Negocio"
      subtitle="Acompanhe a saude da plataforma em tempo real."
      icon={<BarChart3 className="size-5" />}
      error={error}
    >
      <div className="space-y-6">
        {/* Alert banner */}
        {!isLoading && allAlerts.length > 0 && (
          <div role="alert" className="space-y-2">
            {criticalAlerts.map((alert) => (
              <div
                key={alert.metric_key}
                className="flex items-center gap-3 rounded-lg border border-red-500/40 bg-red-500/5 px-4 py-3"
              >
                <AlertTriangle className="size-4 shrink-0 text-red-400" />
                <span className="text-sm text-red-300">{alert.message}</span>
                <span className="ml-auto rounded-full bg-red-500/20 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-red-400">
                  Critico
                </span>
              </div>
            ))}
            {warningAlerts.map((alert) => (
              <div
                key={alert.metric_key}
                className="flex items-center gap-3 rounded-lg border border-amber-500/40 bg-amber-500/5 px-4 py-3"
              >
                <AlertTriangle className="size-4 shrink-0 text-amber-400" />
                <span className="text-sm text-amber-300">{alert.message}</span>
                <span className="ml-auto rounded-full bg-amber-500/20 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-amber-400">
                  Atencao
                </span>
              </div>
            ))}
          </div>
        )}

        {/* Period selector */}
        <div className="flex gap-2">
          {PERIODS.map((p) => (
            <Button
              key={p.value}
              variant={period === p.value ? "default" : "outline"}
              size="sm"
              onClick={() => handlePeriodChange(p.value)}
            >
              {p.label}
            </Button>
          ))}
        </div>

        {/* Metric cards */}
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {isLoading
            ? METRIC_CONFIGS.map((cfg) => <MetricCardSkeleton key={cfg.key} />)
            : metrics
              ? METRIC_CONFIGS.map((cfg) => {
                  const metric = metrics[cfg.key];
                  const isPositiveGood = cfg.key !== "churn";
                  const isPositive = (metric.change_pct ?? 0) >= 0;
                  const isGood = isPositiveGood ? isPositive : !isPositive;

                  // Check if this metric has an active alert
                  const metricAlert = allAlerts.find((a) => (cfg.alertKeys as readonly string[]).includes(a.metric_key));
                  const hasCritical = metricAlert?.severity === "critical";
                  const hasWarning = metricAlert?.severity === "warning";

                  return (
                    <Card
                      key={cfg.key}
                      className={cn(
                        "border-border/40 bg-card/60 backdrop-blur-sm transition-colors",
                        hasCritical && "border-red-500/40 bg-red-500/5",
                        hasWarning && !hasCritical && "border-amber-500/40 bg-amber-500/5",
                      )}
                    >
                      <CardHeader className="pb-2">
                        <CardTitle className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
                          {cfg.label}
                          <TooltipProvider>
                            <Tooltip>
                              <TooltipTrigger className="cursor-help text-muted-foreground/40 transition-colors hover:text-muted-foreground/70">
                                <Info className="size-3.5" />
                              </TooltipTrigger>
                              <TooltipContent side="top" className="max-w-xs text-xs leading-relaxed">
                                {cfg.tooltip}
                              </TooltipContent>
                            </Tooltip>
                          </TooltipProvider>
                          {metricAlert && (
                            <AlertTriangle
                              className={cn(
                                "size-3.5",
                                hasCritical ? "text-red-400" : "text-amber-400",
                              )}
                            />
                          )}
                        </CardTitle>
                      </CardHeader>
                      <CardContent>
                        <p className="text-2xl font-bold">{cfg.format(metric.current)}</p>
                        <div className="mt-1 flex items-center gap-1 text-sm">
                          {isGood ? (
                            <TrendingUp className="size-4 text-emerald-500" />
                          ) : (
                            <TrendingDown className="size-4 text-red-500" />
                          )}
                          <span className={isGood ? "text-emerald-500" : "text-red-500"}>
                            {metric.change_pct !== null
                              ? `${metric.change_pct > 0 ? "+" : ""}${metric.change_pct.toFixed(1)}%`
                              : "—"}
                          </span>
                          <span className="text-muted-foreground">vs periodo anterior</span>
                        </div>
                        {metricAlert && (
                          <p className="mt-2 text-xs text-muted-foreground/70">
                            {metricAlert.message}
                          </p>
                        )}
                      </CardContent>
                    </Card>
                  );
                })
              : null}
        </div>

        {/* Charts */}
        {!isLoading && metrics ? (
          <div className="grid gap-6 lg:grid-cols-2">
            <ChartCard title="MRR" data={metrics.mrr.series} format={formatCurrency} />
            <ChartCard title="Assinantes Ativos" data={metrics.active_subscribers.series} format={formatNumber} />
            <ChartCard title="DAU" data={metrics.dau.series} format={formatNumber} />
            <ChartCard title="Engajamento (DAU/MAU)" data={metrics.engagement.series} format={formatPercent} />
          </div>
        ) : isLoading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="size-6 animate-spin text-muted-foreground" />
          </div>
        ) : null}
      </div>
    </AdminPageShell>
  );
}

/* ---------- Chart Card ---------- */

function ChartCard({
  title,
  data,
  format,
}: {
  title: string;
  data: TimeSeriesPoint[];
  format: (v: number) => string;
}) {
  if (data.length === 0) {
    return (
      <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
        <CardHeader>
          <CardTitle className="text-base">{title}</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-data text-muted-foreground">Sem dados suficientes para exibir grafico.</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
      <CardHeader>
        <CardTitle className="text-base">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <ResponsiveContainer width="100%" height={240}>
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
            <XAxis
              dataKey="date"
              tickFormatter={formatShortDate}
              className="text-xs"
              tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }}
            />
            <YAxis
              tickFormatter={(v: number) => format(v)}
              className="text-xs"
              tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }}
              width={80}
            />
            <RechartsTooltip
              formatter={(value) => [format(Number(value)), title]}
              labelFormatter={(label) => formatShortDate(String(label))}
              contentStyle={{
                backgroundColor: "hsl(var(--card))",
                border: "1px solid hsl(var(--border))",
                borderRadius: "0.5rem",
                fontSize: "0.75rem",
              }}
            />
            <Line
              type="monotone"
              dataKey="value"
              stroke="hsl(var(--primary))"
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
