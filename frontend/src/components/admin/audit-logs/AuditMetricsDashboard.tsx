"use client";

import { useCallback, useEffect, useState } from "react";
import { Loader2, Search, X } from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  AreaChart,
  Area,
  LineChart,
  Line,
} from "recharts";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import type { AuditMetricsResponse, TopAssetsResponse } from "@/components/admin/audit-logs/types";
import { apiRequest } from "@/lib/api-client";

function getMonthStart(): string {
  const now = new Date();
  const start = new Date(now.getFullYear(), now.getMonth(), 1);
  const offset = start.getTimezoneOffset();
  const local = new Date(start.getTime() - offset * 60_000);
  return local.toISOString().slice(0, 16);
}

function getNow(): string {
  const now = new Date();
  const offset = now.getTimezoneOffset();
  const local = new Date(now.getTime() - offset * 60_000);
  return local.toISOString().slice(0, 16);
}

function toIsoOrEmpty(datetimeLocal: string): string {
  if (!datetimeLocal) return "";
  const date = new Date(datetimeLocal);
  if (Number.isNaN(date.getTime())) return "";
  return date.toISOString();
}

function formatDate(dateStr: string): string {
  const d = new Date(dateStr);
  const day = String(d.getDate()).padStart(2, "0");
  const month = String(d.getMonth() + 1).padStart(2, "0");
  return `${day}/${month}`;
}

const numFmt = new Intl.NumberFormat("pt-BR");
const currFmt = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const AXIS_TICK = { fill: "hsl(var(--muted-foreground))", fontSize: 11 };
const TOOLTIP_STYLE = {
  backgroundColor: "hsl(var(--card))",
  border: "1px solid hsl(var(--border))",
  borderRadius: "0.5rem",
  fontSize: "0.75rem",
};

export function AuditMetricsDashboard() {
  const [dateFrom, setDateFrom] = useState(getMonthStart);
  const [dateTo, setDateTo] = useState(getNow);
  const [agentSlug, setAgentSlug] = useState("");

  const [data, setData] = useState<AuditMetricsResponse | null>(null);
  const [topAssets, setTopAssets] = useState<TopAssetsResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadRef = useCallback(async (from: string, to: string, slug: string) => {
    setIsLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      const fromIso = toIsoOrEmpty(from);
      const toIso = toIsoOrEmpty(to);
      if (fromIso) params.set("date_from", fromIso);
      if (toIso) params.set("date_to", toIso);
      if (slug.trim()) params.set("agent_slug", slug.trim());

      const [metricsRes, assetsRes] = await Promise.all([
        apiRequest<AuditMetricsResponse>(
          `/api/v1/admin/audit-logs/metrics?${params.toString()}`
        ),
        apiRequest<TopAssetsResponse>(`/api/v1/admin/audit-logs/top-assets`),
      ]);
      setData(metricsRes);
      setTopAssets(assetsRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar metricas");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadRef(dateFrom, dateTo, agentSlug);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleApply = () => void loadRef(dateFrom, dateTo, agentSlug);

  const handleReset = () => {
    const from = getMonthStart();
    const to = getNow();
    setDateFrom(from);
    setDateTo(to);
    setAgentSlug("");
    void loadRef(from, to, "");
  };

  const summary = data?.summary;
  const isEmpty = !isLoading && summary?.total_calls === 0;

  return (
    <div className="space-y-6">
      {/* Filters */}
      <div className="grid gap-3 rounded-md border p-4 md:grid-cols-4">
        <Input
          type="datetime-local"
          value={dateFrom}
          onChange={(e) => setDateFrom(e.target.value)}
        />
        <Input
          type="datetime-local"
          value={dateTo}
          onChange={(e) => setDateTo(e.target.value)}
        />
        <Input
          placeholder="agent_slug"
          value={agentSlug}
          onChange={(e) => setAgentSlug(e.target.value)}
        />
        <div className="flex gap-2">
          <Button type="button" onClick={handleApply} disabled={isLoading}>
            <Search className="mr-1.5 size-3.5" />
            Aplicar
          </Button>
          <Button type="button" variant="outline" onClick={handleReset} disabled={isLoading}>
            <X className="mr-1.5 size-3.5" />
            Limpar
          </Button>
        </div>
      </div>

      {error && (
        <p className="text-sm text-destructive">{error}</p>
      )}

      {isEmpty && (
        <div className="flex items-center justify-center rounded-lg border border-dashed border-border/60 py-16">
          <p className="text-sm text-muted-foreground">
            Nenhum dado encontrado para o periodo selecionado.
          </p>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          title="Total de Chamadas"
          accentClass="border-l-primary"
          isLoading={isLoading}
        >
          {summary && (
            <>
              <p className="text-2xl font-semibold tracking-tight">
                {numFmt.format(summary.total_calls)}
              </p>
              <div className="mt-2 flex h-1.5 w-full overflow-hidden rounded-full bg-muted">
                {summary.total_calls > 0 && (
                  <>
                    <div
                      className="h-full bg-emerald-500"
                      style={{
                        width: `${(summary.success_calls / summary.total_calls) * 100}%`,
                      }}
                    />
                    <div
                      className="h-full bg-red-500"
                      style={{
                        width: `${(summary.error_calls / summary.total_calls) * 100}%`,
                      }}
                    />
                  </>
                )}
              </div>
              <div className="mt-1 flex justify-between text-[10px] text-muted-foreground">
                <span>{numFmt.format(summary.success_calls)} ok</span>
                <span>{numFmt.format(summary.error_calls)} erro</span>
              </div>
            </>
          )}
        </KpiCard>

        <KpiCard
          title="Tokens Consumidos"
          accentClass="border-l-amber-500"
          isLoading={isLoading}
        >
          {summary && (
            <p className="text-2xl font-semibold tracking-tight">
              {numFmt.format(summary.total_tokens)}
            </p>
          )}
        </KpiCard>

        <KpiCard
          title="Custo Estimado (USD)"
          accentClass="border-l-emerald-500"
          isLoading={isLoading}
        >
          {summary && (
            <p className="text-2xl font-semibold tracking-tight">
              {currFmt.format(summary.estimated_cost_usd)}
            </p>
          )}
        </KpiCard>

        <KpiCard
          title="Tempo Medio"
          accentClass="border-l-cyan-500"
          isLoading={isLoading}
        >
          {summary && (
            <p className="text-2xl font-semibold tracking-tight">
              {(summary.avg_duration_ms / 1000).toFixed(1)}s
            </p>
          )}
        </KpiCard>
      </div>

      {/* Charts Row 1 */}
      {!isEmpty && (
        <div className="grid gap-4 lg:grid-cols-2">
          {/* Calls by Agent */}
          <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
            <CardHeader>
              <CardTitle>Custo por Agente</CardTitle>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <ChartSkeleton />
              ) : data?.calls_by_agent && data.calls_by_agent.length > 0 ? (
                <AgentCostTable agents={data.calls_by_agent} />
              ) : (
                <EmptyChart />
              )}
            </CardContent>
          </Card>

          {/* Tokens by Day */}
          <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
            <CardHeader>
              <CardTitle>Consumo de Tokens no Periodo</CardTitle>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <ChartSkeleton />
              ) : data?.tokens_by_day && data.tokens_by_day.length > 0 ? (
                <ResponsiveContainer width="100%" height={280}>
                  <AreaChart
                    data={data.tokens_by_day}
                    margin={{ top: 4, right: 12, bottom: 0, left: 0 }}
                  >
                    <defs>
                      <linearGradient id="tokenGradient" x1="0" y1="0" x2="0" y2="1">
                        <stop
                          offset="0%"
                          stopColor="hsl(var(--primary))"
                          stopOpacity={0.3}
                        />
                        <stop
                          offset="100%"
                          stopColor="hsl(var(--primary))"
                          stopOpacity={0}
                        />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                    <XAxis
                      dataKey="date"
                      tickFormatter={formatDate}
                      tick={AXIS_TICK}
                    />
                    <YAxis tick={AXIS_TICK} />
                    <RechartsTooltip contentStyle={TOOLTIP_STYLE} />
                    <Area
                      type="monotone"
                      dataKey="tokens"
                      stroke="hsl(var(--primary))"
                      fill="url(#tokenGradient)"
                      strokeWidth={2}
                      name="Tokens"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              ) : (
                <EmptyChart />
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* Charts Row 2 */}
      {!isEmpty && (
        <div className="grid gap-4 lg:grid-cols-2">
          {/* Calls by Day */}
          <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
            <CardHeader>
              <CardTitle>Chamadas por Dia</CardTitle>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <ChartSkeleton />
              ) : data?.calls_by_day && data.calls_by_day.length > 0 ? (
                <ResponsiveContainer width="100%" height={280}>
                  <LineChart
                    data={data.calls_by_day}
                    margin={{ top: 4, right: 12, bottom: 0, left: 0 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                    <XAxis
                      dataKey="date"
                      tickFormatter={formatDate}
                      tick={AXIS_TICK}
                    />
                    <YAxis tick={AXIS_TICK} />
                    <RechartsTooltip contentStyle={TOOLTIP_STYLE} />
                    <Line
                      type="monotone"
                      dataKey="success"
                      stroke="#10b981"
                      strokeWidth={2}
                      dot={false}
                      name="Sucesso"
                    />
                    <Line
                      type="monotone"
                      dataKey="error"
                      stroke="#ef4444"
                      strokeWidth={2}
                      dot={false}
                      name="Erro"
                    />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                <EmptyChart />
              )}
            </CardContent>
          </Card>

          {/* Top Users */}
          <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
            <CardHeader>
              <CardTitle>Top Usuarios por Tokens</CardTitle>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <ChartSkeleton />
              ) : data?.top_users && data.top_users.length > 0 ? (
                <TopUsersTable users={data.top_users} />
              ) : (
                <EmptyChart />
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* Top Assets */}
      {!isEmpty && (
        <Card className="border-border/40 bg-card/60 backdrop-blur-sm">
          <CardHeader>
            <CardTitle>Ativos Mais Analisados (Print &amp; Trade)</CardTitle>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <ChartSkeleton />
            ) : topAssets?.assets && topAssets.assets.length > 0 ? (
              <TopAssetsTable assets={topAssets.assets} />
            ) : (
              <EmptyChart />
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Sub-components                                                      */
/* ------------------------------------------------------------------ */

function KpiCard({
  title,
  accentClass,
  isLoading,
  children,
}: {
  title: string;
  accentClass: string;
  isLoading: boolean;
  children: React.ReactNode;
}) {
  return (
    <Card className={`border-border/40 bg-card/60 backdrop-blur-sm border-l-4 ${accentClass}`}>
      <CardHeader className="pb-0">
        <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
          {title}
        </p>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <div className="space-y-2">
            <div className="h-8 w-24 animate-pulse rounded bg-muted" />
            <div className="h-1.5 w-full animate-pulse rounded-full bg-muted" />
          </div>
        ) : (
          children
        )}
      </CardContent>
    </Card>
  );
}

function ChartSkeleton() {
  return (
    <div className="flex h-[280px] items-center justify-center">
      <Loader2 className="size-6 animate-spin text-muted-foreground" />
    </div>
  );
}

function EmptyChart() {
  return (
    <div className="flex h-[200px] items-center justify-center">
      <p className="text-xs text-muted-foreground">Sem dados</p>
    </div>
  );
}

function TopUsersTable({
  users,
}: {
  users: AuditMetricsResponse["top_users"];
}) {
  const maxTokens = Math.max(...users.map((u) => u.total_tokens), 1);
  const displayed = users.slice(0, 10);

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-border/40 text-left text-muted-foreground">
            <th className="pb-2 pr-2 font-medium">#</th>
            <th className="pb-2 pr-2 font-medium">Usuario</th>
            <th className="pb-2 pr-2 font-medium text-right">Tokens</th>
            <th className="pb-2 pr-2 font-medium text-right">Chamadas</th>
            <th className="pb-2 font-medium text-right">Custo Est.</th>
          </tr>
        </thead>
        <tbody>
          {displayed.map((user, idx) => (
            <tr key={user.user_id} className="border-b border-border/20">
              <td className="py-2 pr-2 text-muted-foreground">{idx + 1}</td>
              <td className="py-2 pr-2">
                <div>
                  <span className="font-medium">{user.user_name || user.user_id}</span>
                  <div className="mt-1 h-1 w-full overflow-hidden rounded-full bg-muted">
                    <div
                      className="h-full rounded-full bg-primary/70"
                      style={{
                        width: `${(user.total_tokens / maxTokens) * 100}%`,
                      }}
                    />
                  </div>
                </div>
              </td>
              <td className="py-2 pr-2 text-right tabular-nums">
                {numFmt.format(user.total_tokens)}
              </td>
              <td className="py-2 pr-2 text-right tabular-nums">
                {numFmt.format(user.total_calls)}
              </td>
              <td className="py-2 text-right tabular-nums">
                {currFmt.format(user.estimated_cost_usd)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function AgentCostTable({
  agents,
}: {
  agents: AuditMetricsResponse["calls_by_agent"];
}) {
  const maxCost = Math.max(...agents.map((a) => a.estimated_cost_usd), 0.01);

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-border/40 text-left text-muted-foreground">
            <th className="pb-2 pr-2 font-medium">Agente</th>
            <th className="pb-2 pr-2 font-medium text-right">Chamadas</th>
            <th className="pb-2 pr-2 font-medium text-right">Tokens</th>
            <th className="pb-2 pr-2 font-medium text-right">Média Resp.</th>
            <th className="pb-2 font-medium text-right">Custo Est.</th>
          </tr>
        </thead>
        <tbody>
          {agents.map((agent) => (
            <tr key={agent.agent_slug} className="border-b border-border/20">
              <td className="py-2 pr-2">
                <div>
                  <span className="font-medium">{agent.agent_name || agent.agent_slug}</span>
                  <div className="mt-1 h-1 w-full overflow-hidden rounded-full bg-muted">
                    <div
                      className="h-full rounded-full bg-emerald-500/70"
                      style={{
                        width: `${(agent.estimated_cost_usd / maxCost) * 100}%`,
                      }}
                    />
                  </div>
                </div>
              </td>
              <td className="py-2 pr-2 text-right tabular-nums">
                <div>
                  <span>{numFmt.format(agent.total)}</span>
                  <div className="mt-0.5 flex justify-end gap-1.5 text-[10px]">
                    <span className="text-emerald-400">{numFmt.format(agent.success)} ok</span>
                    <span className="text-red-400">{numFmt.format(agent.error)} err</span>
                  </div>
                </div>
              </td>
              <td className="py-2 pr-2 text-right tabular-nums">
                {numFmt.format(agent.tokens)}
              </td>
              <td className="py-2 pr-2 text-right tabular-nums">
                {agent.avg_duration_ms > 0
                  ? `${(agent.avg_duration_ms / 1000).toFixed(1)}s`
                  : "—"}
              </td>
              <td className="py-2 text-right tabular-nums font-medium">
                {currFmt.format(agent.estimated_cost_usd)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const DECISION_DOT: Record<string, string> = {
  compra: "bg-emerald-400",
  venda: "bg-red-400",
  neutro: "bg-amber-400",
  ficar_de_fora: "bg-zinc-400",
};

function TopAssetsTable({
  assets,
}: {
  assets: TopAssetsResponse["assets"];
}) {
  const maxCount = Math.max(...assets.map((a) => a.count), 1);

  return (
    <div className="space-y-3">
      {/* Stacked bar legend */}
      <div className="flex items-center gap-3 text-[10px] text-muted-foreground/60">
        {(["compra", "venda", "neutro", "ficar_de_fora"] as const).map((d) => (
          <span key={d} className="flex items-center gap-1">
            <span className={`inline-block size-1.5 rounded-full ${DECISION_DOT[d]}`} />
            {d === "compra" ? "Compra" : d === "venda" ? "Venda" : d === "neutro" ? "Neutro" : "Fora"}
          </span>
        ))}
      </div>

      {/* Asset grid */}
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {assets.map((asset, idx) => {
          const total = asset.count;
          const segments = Object.entries(asset.decisions).sort(
            ([, a], [, b]) => b - a,
          );

          return (
            <div
              key={asset.symbol}
              className="group relative overflow-hidden rounded-lg border border-border/30 bg-white/[0.02] p-3 transition-colors hover:border-border/50 hover:bg-white/[0.04]"
            >
              {/* Rank dot */}
              {idx < 3 && (
                <span className="absolute right-2 top-2 flex size-4 items-center justify-center rounded-full bg-primary/10 text-[9px] font-bold text-primary/60">
                  {idx + 1}
                </span>
              )}

              {/* Ticker + count */}
              <div className="flex items-baseline gap-2">
                <span className="font-mono text-sm font-bold tracking-tight text-foreground">
                  {asset.symbol}
                </span>
                <span className="font-mono text-[10px] tabular-nums text-muted-foreground/50">
                  {numFmt.format(total)}x
                </span>
              </div>

              {/* Decision breakdown */}
              <div className="mt-1.5 flex gap-2">
                {segments.map(([decision, count]) => (
                  <span
                    key={decision}
                    className="flex items-center gap-1 text-[10px] tabular-nums text-muted-foreground/50"
                  >
                    <span className={`inline-block size-1.5 rounded-full ${DECISION_DOT[decision] ?? "bg-zinc-400"}`} />
                    {count}
                  </span>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
