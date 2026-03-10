"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ArrowLeft, Loader2, TrendingDown, TrendingUp } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { apiRequest } from "@/lib/api-client";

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

type MetricsData = {
  mrr: MetricValue;
  churn: MetricValue;
  active_subscribers: MetricValue;
  dau: MetricValue;
  mau: MetricValue;
  engagement: MetricValue;
  period: string;
};

/* ---------- Constants ---------- */

const PERIODS = [
  { value: "7d", label: "7 dias" },
  { value: "30d", label: "30 dias" },
  { value: "90d", label: "90 dias" },
  { value: "ytd", label: "Ano" },
] as const;

const METRIC_CONFIGS = [
  { key: "mrr" as const, label: "MRR", format: formatCurrency, suffix: "" },
  { key: "churn" as const, label: "Churn", format: formatPercent, suffix: "%" },
  { key: "active_subscribers" as const, label: "Assinantes Ativos", format: formatNumber, suffix: "" },
  { key: "dau" as const, label: "DAU", format: formatNumber, suffix: "" },
  { key: "mau" as const, label: "MAU", format: formatNumber, suffix: "" },
  { key: "engagement" as const, label: "Engajamento (DAU/MAU)", format: formatPercent, suffix: "%" },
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

  return (
    <main className="mx-auto max-w-7xl space-y-6 p-6">
      <div className="space-y-2">
        <Link
          href="/admin"
          className="inline-flex items-center gap-1 text-data text-muted-foreground transition-colors hover:text-foreground"
        >
          <ArrowLeft className="size-4" /> Voltar para admin
        </Link>
        <h1 className="text-h1 tracking-tight">Metricas de Negocio</h1>
        <p className="text-data text-muted-foreground">
          Acompanhe a saude da plataforma em tempo real.
        </p>
      </div>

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

      {error ? <p className="text-data text-destructive">{error}</p> : null}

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

                return (
                  <Card key={cfg.key}>
                    <CardHeader className="pb-2">
                      <CardTitle className="text-sm font-medium text-muted-foreground">
                        {cfg.label}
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
    </main>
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
      <Card>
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
    <Card>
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
            <Tooltip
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
