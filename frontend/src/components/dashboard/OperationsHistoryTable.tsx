import { History } from "lucide-react";

import { Button } from "../ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../ui/card";
import { Input } from "../ui/input";
import { Skeleton } from "../ui/skeleton";
import {
  type DashboardHistoryData,
  type DashboardHistoryFilters,
  formatCurrencyFromCents,
  formatDateTime,
  getPeriodLabel
} from "../../lib/dashboard";
import { cn } from "../../lib/utils";

type OperationsHistoryTableProps = {
  data: DashboardHistoryData | null;
  filters: DashboardHistoryFilters;
  isLoading: boolean;
  error: string | null;
  onFiltersChange: (next: Partial<DashboardHistoryFilters>) => void;
  onPageChange: (page: number) => void;
  onRetry: () => void;
};

const PERIODS: DashboardHistoryFilters["period"][] = ["7d", "30d", "90d", "ytd", "all"];
const MARKETS: Array<DashboardHistoryFilters["market"]> = ["all", "b3", "indice", "cripto"];

function HistorySkeleton() {
  return (
    <Card>
      <CardHeader>
        <Skeleton className="h-6 w-56" />
        <Skeleton className="h-4 w-72" />
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-3 md:grid-cols-3">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
        </div>
        <Skeleton className="h-12 w-full" />
        <Skeleton className="h-12 w-full" />
        <Skeleton className="h-12 w-full" />
      </CardContent>
    </Card>
  );
}

export function OperationsHistoryTable({
  data,
  filters,
  isLoading,
  error,
  onFiltersChange,
  onPageChange,
  onRetry
}: OperationsHistoryTableProps) {
  if (isLoading) {
    return <HistorySkeleton />;
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Historico de Operacoes</CardTitle>
          <CardDescription>Falha ao carregar o historico.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-data text-muted-foreground">{error}</p>
          <Button onClick={onRetry}>Tentar novamente</Button>
        </CardContent>
      </Card>
    );
  }

  const pagination = data?.pagination ?? { page: 1, pageSize: 20, total: 0, totalPages: 1 };
  const currentPage = pagination.page;
  const canPrev = currentPage > 1;
  const canNext = currentPage < pagination.totalPages;

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <History className="size-4 text-primary" />
          <CardTitle>Historico de Operacoes</CardTitle>
        </div>
        <CardDescription>Lista completa de trades com filtros e paginacao.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-3 md:grid-cols-3">
          <div className="space-y-1">
            <label className="text-data font-medium" htmlFor="history-period">
              Periodo
            </label>
            <select
              id="history-period"
              className="h-10 w-full rounded-lg border border-input bg-card px-3 text-data text-foreground outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary/50"
              value={filters.period}
              onChange={(event) =>
                onFiltersChange({ period: event.target.value as DashboardHistoryFilters["period"] })
              }
            >
              {PERIODS.map((item) => (
                <option key={item} value={item}>
                  {getPeriodLabel(item)}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-data font-medium" htmlFor="history-market">
              Mercado
            </label>
            <select
              id="history-market"
              className="h-10 w-full rounded-lg border border-input bg-card px-3 text-data text-foreground outline-none transition-colors focus:border-primary focus:ring-1 focus:ring-primary/50"
              value={filters.market}
              onChange={(event) =>
                onFiltersChange({ market: event.target.value as DashboardHistoryFilters["market"] })
              }
            >
              {MARKETS.map((item) => (
                <option key={item} value={item}>
                  {item.toUpperCase()}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-data font-medium" htmlFor="history-asset">
              Ativo
            </label>
            <Input
              id="history-asset"
              placeholder="Ex.: PETR4"
              value={filters.asset}
              onChange={(event) => onFiltersChange({ asset: event.target.value })}
            />
          </div>
        </div>

        {!data || data.emptyState ? (
          <p className="text-data text-muted-foreground">
            Sem operacoes neste periodo. Ajuste os filtros para visualizar outros resultados.
          </p>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-border">
            <table className="w-full min-w-[760px] text-left text-data">
              <thead className="border-b border-border bg-muted/30 text-caption uppercase tracking-wider text-muted-foreground">
                <tr>
                  <th className="px-3 py-2.5">Data</th>
                  <th className="px-3 py-2.5">Ativo</th>
                  <th className="px-3 py-2.5">Mercado</th>
                  <th className="px-3 py-2.5">Entrada</th>
                  <th className="px-3 py-2.5">Saida</th>
                  <th className="px-3 py-2.5">Volume</th>
                  <th className="px-3 py-2.5">P&amp;L</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((item) => (
                  <tr
                    key={`${item.operationId}-${item.timestamp}`}
                    className="border-b border-border/40 transition-colors hover:bg-muted/20"
                  >
                    <td className="px-3 py-2.5 font-mono text-muted-foreground">{formatDateTime(item.timestamp)}</td>
                    <td className="px-3 py-2.5 font-semibold">{item.asset || "-"}</td>
                    <td className="px-3 py-2.5 text-muted-foreground">{item.market.toUpperCase()}</td>
                    <td className="px-3 py-2.5 font-mono">{formatCurrencyFromCents(item.entryPriceCents)}</td>
                    <td className="px-3 py-2.5 font-mono">{formatCurrencyFromCents(item.exitPriceCents)}</td>
                    <td className="px-3 py-2.5 font-mono">{item.volume}</td>
                    <td className={cn("px-3 py-2.5 font-mono font-semibold", item.pnlCents >= 0 ? "text-profit" : "text-loss")}>
                      {formatCurrencyFromCents(item.pnlCents)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="flex items-center justify-between gap-3">
          <p className="text-caption text-muted-foreground">
            Pagina <span className="font-mono">{pagination.page}</span> de{" "}
            <span className="font-mono">{pagination.totalPages}</span> &bull;{" "}
            <span className="font-mono">{pagination.total}</span> registros
          </p>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" disabled={!canPrev} onClick={() => onPageChange(currentPage - 1)}>
              Anterior
            </Button>
            <Button variant="outline" size="sm" disabled={!canNext} onClick={() => onPageChange(currentPage + 1)}>
              Proxima
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
