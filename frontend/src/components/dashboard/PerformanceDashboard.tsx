import { TrendingUp } from "lucide-react";

import { Button } from "../ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../ui/card";
import { Skeleton } from "../ui/skeleton";
import {
  type DashboardPerformanceData,
  type DashboardPeriod,
  formatCurrencyFromCents,
  formatMultiple,
  formatPercent,
  getPeriodLabel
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
  padding: number
): string {
  if (values.length === 0) {
    return "";
  }
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const usableWidth = width - padding * 2;
  const usableHeight = height - padding * 2;

  return values
    .map((value, index) => {
      const x = padding + (usableWidth * index) / Math.max(values.length - 1, 1);
      const y = padding + usableHeight - ((value - min) / range) * usableHeight;
      return `${x},${y}`;
    })
    .join(" ");
}

function PerformanceSkeleton() {
  return (
    <Card>
      <CardHeader>
        <Skeleton className="h-6 w-52" />
        <Skeleton className="h-4 w-72" />
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-3 md:grid-cols-3">
          <Skeleton className="h-20 w-full" />
          <Skeleton className="h-20 w-full" />
          <Skeleton className="h-20 w-full" />
        </div>
        <Skeleton className="h-72 w-full" />
      </CardContent>
    </Card>
  );
}

export function PerformanceDashboard({
  data,
  period,
  isLoading,
  error,
  isSlowLoad,
  onPeriodChange,
  onRetry
}: PerformanceDashboardProps) {
  if (isLoading) {
    return <PerformanceSkeleton />;
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Performance da Carteira vs CDI</CardTitle>
          <CardDescription>Falha ao carregar os dados de performance.</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          <p className="text-data text-muted-foreground">{error}</p>
          <Button onClick={onRetry}>Tentar novamente</Button>
        </CardContent>
      </Card>
    );
  }

  if (!data || data.emptyState) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Performance da Carteira vs CDI</CardTitle>
          <CardDescription>Resultado visivel primeiro.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-data text-muted-foreground">
            Ainda nao encontramos operacoes para gerar o comparativo. Assim que os dados forem inseridos,
            o grafico sera atualizado automaticamente.
          </p>
          <div className="flex gap-2">
            {PERIODS.map((item) => (
              <Button
                key={item}
                variant={item === period ? "default" : "outline"}
                size="sm"
                onClick={() => onPeriodChange(item)}
              >
                {getPeriodLabel(item)}
              </Button>
            ))}
          </div>
        </CardContent>
      </Card>
    );
  }

  const width = 920;
  const height = 300;
  const padding = 20;
  const portfolioPoints = buildPolylinePoints(
    data.series.map((point) => point.portfolioReturnPct),
    width,
    height,
    padding
  );
  const cdiPoints = buildPolylinePoints(
    data.series.map((point) => point.cdiReturnPct),
    width,
    height,
    padding
  );

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <TrendingUp className="size-4 text-primary" />
          <CardTitle>Performance da Carteira vs CDI</CardTitle>
        </div>
        <CardDescription>
          Evolucao de rentabilidade para o periodo selecionado. Atualizado em tempo real.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          {PERIODS.map((item) => (
            <Button
              key={item}
              variant={item === period ? "default" : "outline"}
              size="sm"
              onClick={() => onPeriodChange(item)}
            >
              {getPeriodLabel(item)}
            </Button>
          ))}
          {isSlowLoad ? (
            <span className="text-caption text-caution">Carregamento acima de 3s neste dispositivo.</span>
          ) : null}
        </div>

        <div className="stagger-children grid gap-3 md:grid-cols-3">
          <Card size="sm">
            <CardHeader>
              <CardDescription>Rentabilidade total</CardDescription>
              <CardTitle className={cn("font-mono", data.kpis.totalReturnPct >= 0 ? "text-profit" : "text-loss")}>
                {formatPercent(data.kpis.totalReturnPct)}
              </CardTitle>
            </CardHeader>
          </Card>

          <Card size="sm">
            <CardHeader>
              <CardDescription>Rentabilidade vs CDI</CardDescription>
              <CardTitle className="font-mono">{formatMultiple(data.kpis.vsCdiMultiple)}</CardTitle>
            </CardHeader>
          </Card>

          <Card size="sm">
            <CardHeader>
              <CardDescription>Saldo atual</CardDescription>
              <CardTitle className="font-mono">{formatCurrencyFromCents(data.kpis.currentBalanceCents)}</CardTitle>
            </CardHeader>
          </Card>
        </div>

        <div className="rounded-lg border border-border bg-card p-2">
          <svg
            aria-label="Grafico de linha de performance da carteira e CDI"
            viewBox={`0 0 ${width} ${height}`}
            className="h-72 w-full"
            role="img"
          >
            <polyline
              fill="none"
              points={portfolioPoints}
              stroke="currentColor"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={3}
              className="text-profit"
            />
            <polyline
              fill="none"
              points={cdiPoints}
              stroke="currentColor"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              className="text-info"
            />
          </svg>
          <div className="mt-2 flex items-center gap-4 text-caption text-muted-foreground">
            <span className="inline-flex items-center gap-1">
              <span className="inline-block size-2 rounded-full bg-profit" />
              Carteira
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="inline-block size-2 rounded-full bg-info" />
              CDI
            </span>
            <span>Atualizado: {new Date(data.updatedAt).toLocaleString("pt-BR")}</span>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
