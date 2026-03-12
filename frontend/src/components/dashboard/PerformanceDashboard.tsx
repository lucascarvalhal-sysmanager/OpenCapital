import { RefreshCw, TrendingUp } from "lucide-react";

import { Button } from "../ui/button";
import { Skeleton } from "../ui/skeleton";
import {
  type DashboardPerformanceData,
  type DashboardPeriod,
  formatCurrencyFromCents,
  formatMultiple,
  formatPercent,
  getPeriodLabel,
} from "../../lib/dashboard";
import { cn } from "../../lib/utils";

type PerformanceDashboardProps = {
  data: DashboardPerformanceData | null;
  period: DashboardPeriod;
  isLoading: boolean;
  error: string | null;
  isSlowLoad: boolean;
  onPeriodChange: (period: DashboardPeriod) => void;
  onRetry: () => void;
};

const PERIODS: DashboardPeriod[] = ["7d", "30d", "90d", "ytd", "all"];

function buildPolylinePoints(
  values: number[],
  width: number,
  height: number,
  padding: number,
): string {
  if (values.length === 0) return "";
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const usableWidth = width - padding * 2;
  const usableHeight = height - padding * 2;

  return values
    .map((value, index) => {
      const x =
        padding + (usableWidth * index) / Math.max(values.length - 1, 1);
      const y =
        padding + usableHeight - ((value - min) / range) * usableHeight;
      return `${x},${y}`;
    })
    .join(" ");
}

function buildAreaPath(
  values: number[],
  width: number,
  height: number,
  padding: number,
): string {
  if (values.length === 0) return "";
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const usableWidth = width - padding * 2;
  const usableHeight = height - padding * 2;

  const points = values.map((value, index) => {
    const x =
      padding + (usableWidth * index) / Math.max(values.length - 1, 1);
    const y = padding + usableHeight - ((value - min) / range) * usableHeight;
    return { x, y };
  });

  const lineSegments = points.map((p) => `L${p.x},${p.y}`).join(" ");
  const bottomRight = `L${points[points.length - 1].x},${height}`;
  const bottomLeft = `L${points[0].x},${height}`;

  return `M${points[0].x},${points[0].y} ${lineSegments} ${bottomRight} ${bottomLeft} Z`;
}

function PerformanceSkeleton() {
  return (
    <section className="space-y-4">
      <div className="flex items-center gap-3">
        <Skeleton className="size-7 rounded-lg" />
        <Skeleton className="h-4 w-40" />
        <div className="h-px flex-1 bg-border/10" />
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        <Skeleton className="h-20 w-full rounded-xl" />
        <Skeleton className="h-20 w-full rounded-xl" />
        <Skeleton className="h-20 w-full rounded-xl" />
      </div>
      <Skeleton className="h-72 w-full rounded-xl" />
    </section>
  );
}

export function PerformanceDashboard({
  data,
  period,
  isLoading,
  error,
  isSlowLoad,
  onPeriodChange,
  onRetry,
}: PerformanceDashboardProps) {
  if (isLoading) return <PerformanceSkeleton />;

  if (error) {
    return (
      <section className="space-y-4">
        <SectionHeader />
        <div className="rounded-xl border border-border/40 bg-card p-6">
          <p className="text-data text-muted-foreground/60">{error}</p>
          <Button
            variant="outline"
            size="sm"
            onClick={onRetry}
            className="mt-3 border-border/20"
          >
            <RefreshCw className="mr-2 size-3" />
            Tentar novamente
          </Button>
        </div>
      </section>
    );
  }

  if (!data || data.emptyState) {
    return (
      <section className="space-y-4">
        <SectionHeader />
        <PeriodTabs current={period} onChange={onPeriodChange} />
        <div className="rounded-xl border border-dashed border-border/15 p-8 text-center">
          <p className="text-data text-muted-foreground/60">
            Ainda nao encontramos operacoes para gerar o comparativo.
            Assim que os dados forem inseridos, o grafico sera atualizado.
          </p>
        </div>
      </section>
    );
  }

  const width = 920;
  const height = 300;
  const padding = 24;
  const portfolioValues = data.series.map((p) => p.portfolioReturnPct);
  const cdiValues = data.series.map((p) => p.cdiReturnPct);
  const portfolioPoints = buildPolylinePoints(
    portfolioValues,
    width,
    height,
    padding,
  );
  const cdiPoints = buildPolylinePoints(cdiValues, width, height, padding);
  const portfolioArea = buildAreaPath(
    portfolioValues,
    width,
    height,
    padding,
  );

  return (
    <section className="space-y-5">
      <SectionHeader />

      {/* Period pills + slow load warning */}
      <div className="flex flex-wrap items-center gap-3">
        <PeriodTabs current={period} onChange={onPeriodChange} />
        {isSlowLoad && (
          <span className="text-[10px] text-caution/60">
            Carregamento lento neste dispositivo
          </span>
        )}
      </div>

      {/* KPI trio */}
      <div className="grid gap-3 sm:grid-cols-3">
        <KpiCard
          label="Rentabilidade total"
          value={formatPercent(data.kpis.totalReturnPct)}
          accent={data.kpis.totalReturnPct >= 0 ? "profit" : "loss"}
        />
        <KpiCard
          label="vs CDI"
          value={formatMultiple(data.kpis.vsCdiMultiple)}
        />
        <KpiCard
          label="Saldo atual"
          value={formatCurrencyFromCents(data.kpis.currentBalanceCents)}
        />
      </div>

      {/* Chart */}
      <div className="overflow-hidden rounded-xl border border-border/40 bg-card">
        <svg
          aria-label="Grafico de linha de performance da carteira e CDI"
          viewBox={`0 0 ${width} ${height}`}
          className="h-72 w-full"
          role="img"
        >
          <defs>
            <linearGradient id="profit-fill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="var(--color-profit)" stopOpacity="0.12" />
              <stop offset="100%" stopColor="var(--color-profit)" stopOpacity="0" />
            </linearGradient>
          </defs>

          {/* Horizontal grid lines */}
          {[0.2, 0.4, 0.6, 0.8].map((frac) => (
            <line
              key={frac}
              x1={padding}
              y1={padding + (height - padding * 2) * frac}
              x2={width - padding}
              y2={padding + (height - padding * 2) * frac}
              stroke="currentColor"
              strokeWidth={0.5}
              className="text-border/10"
            />
          ))}

          {/* Portfolio area fill */}
          <path d={portfolioArea} fill="url(#profit-fill)" />

          {/* CDI line */}
          <polyline
            fill="none"
            points={cdiPoints}
            stroke="currentColor"
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            strokeDasharray="4 3"
            className="text-info/50"
          />

          {/* Portfolio line */}
          <polyline
            fill="none"
            points={portfolioPoints}
            stroke="currentColor"
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2.5}
            className="text-profit"
          />
        </svg>

        {/* Legend */}
        <div className="flex items-center gap-5 border-t border-border/8 px-4 py-2.5">
          <span className="flex items-center gap-1.5 text-[10px] text-muted-foreground/60">
            <span className="inline-block h-[2px] w-3 rounded-full bg-profit" />
            Carteira
          </span>
          <span className="flex items-center gap-1.5 text-[10px] text-muted-foreground/60">
            <span className="inline-block h-[2px] w-3 rounded-full border-t border-dashed border-info/50" />
            CDI
          </span>
          <span className="ml-auto font-mono text-[9px] text-muted-foreground/40">
            {new Date(data.updatedAt).toLocaleString("pt-BR")}
          </span>
        </div>
      </div>
    </section>
  );
}

/* ─── Sub-components ─── */

function SectionHeader() {
  return (
    <div className="flex items-center gap-3">
      <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
        <TrendingUp className="size-3.5 text-primary" />
      </div>
      <h2
        className="text-[15px] tracking-tight text-foreground/80"
      >
        Performance da Carteira
      </h2>
      <div className="h-px flex-1 bg-gradient-to-r from-border/15 to-transparent" />
    </div>
  );
}

function PeriodTabs({
  current,
  onChange,
}: {
  current: DashboardPeriod;
  onChange: (p: DashboardPeriod) => void;
}) {
  return (
    <div className="inline-flex items-center gap-px rounded-lg border border-border/40 bg-card p-0.5">
      {PERIODS.map((p) => (
        <button
          key={p}
          type="button"
          onClick={() => onChange(p)}
          className={cn(
            "rounded-md px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider transition-all duration-200",
            p === current
              ? "bg-primary/15 text-primary"
              : "text-muted-foreground/30 hover:text-muted-foreground/60",
          )}
        >
          {getPeriodLabel(p)}
        </button>
      ))}
    </div>
  );
}

function KpiCard({
  label,
  value,
  accent,
}: {
  label: string;
  value: string;
  accent?: "profit" | "loss";
}) {
  return (
    <div className="rounded-xl border border-border/40 bg-card px-4 py-3.5 transition-colors hover:bg-card/80">
      <p className="text-[10px] uppercase tracking-wider text-muted-foreground/60">
        {label}
      </p>
      <p
        className={cn(
          "mt-1 font-mono text-[18px] font-semibold tracking-tight",
          accent === "profit" && "text-profit",
          accent === "loss" && "text-loss",
          !accent && "text-foreground/80",
        )}
      >
        {value}
      </p>
    </div>
  );
}
