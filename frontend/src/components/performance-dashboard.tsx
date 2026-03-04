"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { getDashboardPerformance, type PerformancePoint } from "@/lib/dashboard";

type Period = "7d" | "30d" | "90d" | "all";

const PERIODS: Period[] = ["7d", "30d", "90d", "all"];

function formatCurrency(value: number): string {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
    maximumFractionDigits: 2,
  }).format(value);
}

function buildPath(points: number[], width: number, height: number): string {
  if (points.length === 0) return "";
  const max = Math.max(...points);
  const min = Math.min(...points);
  const range = Math.max(max - min, 1);
  return points
    .map((value, index) => {
      const x = (index / Math.max(points.length - 1, 1)) * width;
      const y = height - ((value - min) / range) * height;
      return `${index === 0 ? "M" : "L"}${x.toFixed(2)} ${y.toFixed(2)}`;
    })
    .join(" ");
}

function buildAltDescription(points: PerformancePoint[]): string {
  if (points.length === 0) return "Sem dados de performance para o periodo selecionado.";
  const first = points[0];
  const last = points[points.length - 1];
  return `No periodo selecionado, a carteira saiu de ${formatCurrency(first.portfolioValue)} para ${formatCurrency(last.portfolioValue)}. O CDI saiu de ${formatCurrency(first.cdiValue)} para ${formatCurrency(last.cdiValue)}.`;
}

export function PerformanceDashboard() {
  const [period, setPeriod] = useState<Period>("30d");
  const query = useQuery({
    queryKey: ["dashboard-performance", period],
    queryFn: () => getDashboardPerformance(period),
  });

  const chartPath = useMemo(() => {
    const points = query.data?.portfolioVsCdi ?? [];
    return {
      portfolio: buildPath(
        points.map((item) => item.portfolioValue),
        560,
        220
      ),
      cdi: buildPath(
        points.map((item) => item.cdiValue),
        560,
        220
      ),
      alt: buildAltDescription(points),
    };
  }, [query.data]);

  if (query.isLoading) {
    return (
      <section className="rounded-lg border border-border bg-card p-4" role="article">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold">Performance</h2>
          <Skeleton className="h-8 w-40" />
        </div>
        <div className="grid gap-3 sm:grid-cols-3">
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
        </div>
        <Skeleton className="mt-4 h-56 w-full" />
      </section>
    );
  }

  if (query.isError || !query.data) {
    return (
      <section className="rounded-lg border border-border bg-card p-4" role="article">
        <h2 className="text-lg font-semibold">Performance</h2>
        <p role="alert" className="mt-3 text-sm text-destructive">
          Nao foi possivel carregar os dados de performance.
        </p>
      </section>
    );
  }

  return (
    <section className="rounded-lg border border-border bg-card p-4" role="article">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-semibold">Performance</h2>
        <div className="flex gap-1" aria-label="Periodo do dashboard">
          {PERIODS.map((option) => (
            <Button
              key={option}
              variant={period === option ? "default" : "outline"}
              size="sm"
              onClick={() => setPeriod(option)}
            >
              {option}
            </Button>
          ))}
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        <div className="rounded border border-border p-3">
          <p className="text-xs text-muted-foreground">Acertividade</p>
          <p className="text-lg font-semibold">{query.data.accuracyRate.toFixed(1)}%</p>
        </div>
        <div className="rounded border border-border p-3">
          <p className="text-xs text-muted-foreground">P&L (R$)</p>
          <p className="text-lg font-semibold">{formatCurrency(query.data.pnlAbsolute)}</p>
        </div>
        <div className="rounded border border-border p-3">
          <p className="text-xs text-muted-foreground">P&L (%)</p>
          <p className="text-lg font-semibold">{query.data.pnlPercent.toFixed(2)}%</p>
        </div>
      </div>

      <div className="mt-4 rounded border border-border bg-background p-3">
        <svg viewBox="0 0 560 220" className="h-56 w-full" aria-hidden="true">
          <path d={chartPath.cdi} fill="none" stroke="#64748b" strokeWidth="2" />
          <path d={chartPath.portfolio} fill="none" stroke="#22c55e" strokeWidth="2" />
        </svg>
        <p className="text-xs text-muted-foreground" role="note">
          Linha verde: carteira | Linha cinza: CDI
        </p>
        <p className="sr-only" role="status" aria-live="polite">
          {chartPath.alt}
        </p>
      </div>
    </section>
  );
}
