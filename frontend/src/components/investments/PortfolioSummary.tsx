"use client";

import { useMemo } from "react";
import { ArrowUpRight, ArrowDownRight, Building2, Layers } from "lucide-react";

import { Skeleton } from "../ui/skeleton";
import type { PortfolioSummary as PortfolioSummaryData } from "../../lib/investments";
import { formatCurrency } from "../../lib/investments";
import { cn } from "../../lib/utils";

type PortfolioSummaryProps = {
  data: PortfolioSummaryData | null;
  isLoading: boolean;
  error: string | null;
};

const TYPE_META: Record<string, { color: string; ringColor: string; label: string }> = {
  FIXED_INCOME: { color: "#227BFD", ringColor: "text-blue-500", label: "Renda Fixa" },
  SECURITY: { color: "#818CF8", ringColor: "text-indigo-400", label: "Titulos" },
  MUTUAL_FUND: { color: "#A78BFA", ringColor: "text-violet-400", label: "Fundos" },
  EQUITY: { color: "#22C55E", ringColor: "text-emerald-500", label: "Acoes" },
  ETF: { color: "#F59E0B", ringColor: "text-amber-500", label: "ETFs" },
  COE: { color: "#F43F5E", ringColor: "text-rose-500", label: "COE" },
};

function DonutChart({
  segments,
  totalBalance,
}: {
  segments: { type: string; balance: number }[];
  totalBalance: number;
}) {
  const size = 180;
  const strokeWidth = 22;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const center = size / 2;

  const arcs = useMemo(() => {
    const pcts = segments.map((seg) =>
      totalBalance > 0 ? seg.balance / totalBalance : 0,
    );
    return segments.map((seg, i) => {
      const pct = pcts[i];
      const preceding = pcts.slice(0, i).reduce((a, b) => a + b, 0);
      const offset = circumference * (1 - preceding);
      const length = circumference * pct;
      const meta = TYPE_META[seg.type] ?? { color: "#6B7280", ringColor: "text-gray-500", label: seg.type };
      return { ...seg, offset, length, color: meta.color };
    });
  }, [segments, totalBalance, circumference]);

  return (
    <div className="relative">
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        className="drop-shadow-[0_0_20px_rgba(28,124,84,0.08)]"
      >
        {/* Background ring */}
        <circle
          cx={center}
          cy={center}
          r={radius}
          fill="none"
          stroke="currentColor"
          strokeWidth={strokeWidth}
          className="text-border/8"
        />
        {/* Segments */}
        {arcs.map((arc) => (
          <circle
            key={arc.type}
            cx={center}
            cy={center}
            r={radius}
            fill="none"
            stroke={arc.color}
            strokeWidth={strokeWidth}
            strokeDasharray={`${arc.length} ${circumference - arc.length}`}
            strokeDashoffset={arc.offset}
            strokeLinecap="round"
            transform={`rotate(-90 ${center} ${center})`}
            className="transition-all duration-700"
          />
        ))}
      </svg>
      {/* Center label */}
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-[9px] font-bold uppercase tracking-[0.2em] text-muted-foreground/40">
          Total
        </span>
        <span className="font-mono text-[17px] font-bold tracking-tight text-foreground/90">
          {formatCurrency(totalBalance)}
        </span>
      </div>
    </div>
  );
}

function SummarySkeleton() {
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[1, 2, 3].map((i) => (
          <div key={i} className="rounded-2xl border border-border/10 bg-card p-5">
            <Skeleton className="h-3 w-20" />
            <Skeleton className="mt-3 h-7 w-32" />
          </div>
        ))}
      </div>
      <div className="flex items-center justify-center py-8">
        <Skeleton className="size-[180px] rounded-full" />
      </div>
    </div>
  );
}

export function PortfolioSummary({ data, isLoading, error }: PortfolioSummaryProps) {
  if (isLoading) return <SummarySkeleton />;

  if (error) {
    return (
      <div className="rounded-xl border border-loss/20 bg-loss/5 px-5 py-4 text-sm text-loss/80">
        {error}
      </div>
    );
  }

  if (!data || data.investmentsCount === 0) return null;

  const totalBalance = data.totalBalance;
  const totalProfit = data.byType.reduce((sum, t) => sum + t.balance, 0);
  const isPositive = totalProfit >= 0;

  return (
    <section className="space-y-6">
      {/* Hero KPI row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {/* Primary: Total balance */}
        <div className="relative overflow-hidden rounded-2xl border border-border/10 bg-gradient-to-br from-card to-card/60 p-5">
          <div className="pointer-events-none absolute -right-4 -top-4 size-24 rounded-full bg-gradient-to-br from-profit/[0.04] to-transparent blur-xl" />
          <p className="text-[9px] font-bold uppercase tracking-[0.18em] text-muted-foreground/50">
            Patrimonio Total
          </p>
          <p className="mt-2 font-mono text-[26px] font-bold tracking-tight text-foreground">
            {formatCurrency(totalBalance)}
          </p>
          <div className="mt-2 flex items-center gap-1">
            {isPositive ? (
              <ArrowUpRight className="size-3 text-profit" />
            ) : (
              <ArrowDownRight className="size-3 text-loss" />
            )}
            <span
              className={cn(
                "font-mono text-[11px] font-semibold",
                isPositive ? "text-profit" : "text-loss",
              )}
            >
              {data.byType.length} classes de ativos
            </span>
          </div>
        </div>

        {/* Institutions */}
        <div className="rounded-2xl border border-border/10 bg-card p-5 transition-colors hover:bg-card/80">
          <div className="flex items-center gap-2">
            <Building2 className="size-3.5 text-info/50" />
            <p className="text-[9px] font-bold uppercase tracking-[0.18em] text-muted-foreground/50">
              Instituicoes
            </p>
          </div>
          <p className="mt-2 font-mono text-[26px] font-bold tracking-tight text-foreground">
            {data.institutionsCount}
          </p>
          <p className="mt-1 text-[10px] text-muted-foreground/40">
            conectadas via Pluggy
          </p>
        </div>

        {/* Total investments */}
        <div className="rounded-2xl border border-border/10 bg-card p-5 transition-colors hover:bg-card/80">
          <div className="flex items-center gap-2">
            <Layers className="size-3.5 text-primary/50" />
            <p className="text-[9px] font-bold uppercase tracking-[0.18em] text-muted-foreground/50">
              Investimentos
            </p>
          </div>
          <p className="mt-2 font-mono text-[26px] font-bold tracking-tight text-foreground">
            {data.investmentsCount}
          </p>
          <p className="mt-1 text-[10px] text-muted-foreground/40">
            posicoes ativas
          </p>
        </div>
      </div>

      {/* Allocation chart + breakdown */}
      {data.byType.length > 0 && (
        <div className="overflow-hidden rounded-2xl border border-border/10 bg-card">
          <div className="border-b border-border/8 px-5 py-3">
            <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-muted-foreground/50">
              Alocacao da Carteira
            </p>
          </div>

          <div className="flex flex-col items-center gap-8 p-6 sm:flex-row sm:justify-center sm:gap-12">
            {/* Donut chart */}
            <DonutChart segments={data.byType} totalBalance={totalBalance} />

            {/* Legend + bars */}
            <div className="w-full max-w-xs space-y-3">
              {data.byType.map((item) => {
                const pct = totalBalance > 0 ? (item.balance / totalBalance) * 100 : 0;
                const meta = TYPE_META[item.type] ?? { color: "#6B7280", ringColor: "text-gray-500", label: item.type };
                return (
                  <div key={item.type} className="group">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2.5">
                        <div
                          className="size-2.5 rounded-full ring-2 ring-offset-1 ring-offset-background"
                          style={{ backgroundColor: meta.color, boxShadow: `0 0 6px ${meta.color}40` }}
                        />
                        <span className="text-[12px] font-medium text-foreground/70 transition-colors group-hover:text-foreground">
                          {meta.label}
                        </span>
                        <span className="rounded bg-muted/30 px-1.5 py-[1px] font-mono text-[9px] text-muted-foreground/40">
                          {item.count}
                        </span>
                      </div>
                      <div className="text-right">
                        <span className="font-mono text-[12px] font-medium text-foreground/70">
                          {formatCurrency(item.balance)}
                        </span>
                      </div>
                    </div>
                    {/* Mini progress */}
                    <div className="mt-1.5 flex items-center gap-2">
                      <div className="h-[3px] flex-1 overflow-hidden rounded-full bg-border/10">
                        <div
                          className="h-full rounded-full transition-all duration-700"
                          style={{ width: `${pct}%`, backgroundColor: meta.color }}
                        />
                      </div>
                      <span className="w-10 text-right font-mono text-[10px] text-muted-foreground/40">
                        {pct.toFixed(1)}%
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
