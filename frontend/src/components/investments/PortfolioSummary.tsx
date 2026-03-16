import { PieChart, TrendingUp, Building2, BarChart3 } from "lucide-react";

import { Skeleton } from "../ui/skeleton";
import type { PortfolioSummary as PortfolioSummaryData } from "../../lib/investments";
import { formatCurrency } from "../../lib/investments";

type PortfolioSummaryProps = {
  data: PortfolioSummaryData | null;
  isLoading: boolean;
  error: string | null;
};

const TYPE_COLORS: Record<string, string> = {
  FIXED_INCOME: "bg-blue-500",
  SECURITY: "bg-indigo-500",
  MUTUAL_FUND: "bg-violet-500",
  EQUITY: "bg-emerald-500",
  ETF: "bg-amber-500",
  COE: "bg-rose-500",
};

function SummarySkeleton() {
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        {[1, 2, 3].map((i) => (
          <div key={i} className="rounded-xl border border-border/40 bg-card px-4 py-3.5">
            <Skeleton className="h-3 w-20" />
            <Skeleton className="mt-2 h-6 w-28" />
          </div>
        ))}
      </div>
      <div className="rounded-xl border border-border/40 bg-card p-4">
        <Skeleton className="h-4 w-32" />
        <div className="mt-3 space-y-2">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-5 w-full" />
          ))}
        </div>
      </div>
    </div>
  );
}

export function PortfolioSummary({ data, isLoading, error }: PortfolioSummaryProps) {
  if (isLoading) return <SummarySkeleton />;

  if (error) {
    return (
      <div className="rounded-lg border border-destructive/30 bg-destructive/5 px-4 py-3 text-sm text-destructive">
        {error}
      </div>
    );
  }

  if (!data || data.investmentsCount === 0) return null;

  const totalBalance = data.totalBalance;

  return (
    <section className="space-y-4">
      {/* Section header */}
      <div className="flex items-center gap-3">
        <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
          <TrendingUp className="size-3.5 text-primary" />
        </div>
        <h2 className="text-[15px] tracking-tight text-foreground/80">
          Resumo da Carteira
        </h2>
        <div className="h-px flex-1 bg-gradient-to-r from-border/15 to-transparent" />
      </div>

      {/* KPI cards */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="rounded-xl border border-border/40 bg-card px-4 py-3.5">
          <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground/60">
            Saldo Total
          </p>
          <p className="mt-1 font-mono text-[18px] font-semibold text-foreground">
            {formatCurrency(totalBalance)}
          </p>
        </div>

        <div className="rounded-xl border border-border/40 bg-card px-4 py-3.5">
          <div className="flex items-center gap-1.5">
            <Building2 className="size-3 text-muted-foreground/60" />
            <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground/60">
              Instituicoes
            </p>
          </div>
          <p className="mt-1 font-mono text-[18px] font-semibold text-foreground">
            {data.institutionsCount}
          </p>
        </div>

        <div className="rounded-xl border border-border/40 bg-card px-4 py-3.5">
          <div className="flex items-center gap-1.5">
            <BarChart3 className="size-3 text-muted-foreground/60" />
            <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground/60">
              Investimentos
            </p>
          </div>
          <p className="mt-1 font-mono text-[18px] font-semibold text-foreground">
            {data.investmentsCount}
          </p>
        </div>
      </div>

      {/* Distribution by type */}
      {data.byType.length > 0 && (
        <div className="rounded-xl border border-border/40 bg-card p-4">
          <div className="flex items-center gap-2">
            <PieChart className="size-3.5 text-muted-foreground/60" />
            <p className="text-xs font-medium text-muted-foreground">
              Distribuicao por Tipo
            </p>
          </div>
          <div className="mt-3 space-y-2">
            {data.byType.map((item) => {
              const pct = totalBalance > 0 ? (item.balance / totalBalance) * 100 : 0;
              const color = TYPE_COLORS[item.type] ?? "bg-gray-500";
              return (
                <div key={item.type} className="flex items-center gap-3">
                  <div className={`size-2.5 shrink-0 rounded-full ${color}`} />
                  <span className="min-w-0 flex-1 truncate text-sm">
                    {item.label}
                    <span className="ml-1 text-xs text-muted-foreground">
                      ({item.count})
                    </span>
                  </span>
                  <span className="font-mono text-sm">
                    {formatCurrency(item.balance)}
                  </span>
                  <span className="w-12 text-right font-mono text-xs text-muted-foreground">
                    {pct.toFixed(1)}%
                  </span>
                </div>
              );
            })}
          </div>

          {/* Progress bar */}
          <div className="mt-3 flex h-2 overflow-hidden rounded-full bg-muted/30">
            {data.byType.map((item) => {
              const pct = totalBalance > 0 ? (item.balance / totalBalance) * 100 : 0;
              const color = TYPE_COLORS[item.type] ?? "bg-gray-500";
              return (
                <div
                  key={item.type}
                  className={`${color} transition-all`}
                  style={{ width: `${pct}%` }}
                />
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
