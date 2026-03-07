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
          <p className="text-sm text-muted-foreground">{error}</p>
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
        <CardTitle>Historico de Operacoes</CardTitle>
        <CardDescription>Lista completa de trades com filtros e paginacao.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-3 md:grid-cols-3">
          <div className="space-y-1">
            <label className="text-sm font-medium" htmlFor="history-period">
              Periodo
            </label>
            <select
              id="history-period"
              className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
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
            <label className="text-sm font-medium" htmlFor="history-market">
              Mercado
            </label>
            <select
              id="history-market"
              className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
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
            <label className="text-sm font-medium" htmlFor="history-asset">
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
          <p className="text-sm text-muted-foreground">
            Sem operacoes neste periodo. Ajuste os filtros para visualizar outros resultados.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead className="border-b border-border text-muted-foreground">
                <tr>
                  <th className="py-2 pr-3">Data</th>
                  <th className="py-2 pr-3">Ativo</th>
                  <th className="py-2 pr-3">Mercado</th>
                  <th className="py-2 pr-3">Entrada</th>
                  <th className="py-2 pr-3">Saida</th>
                  <th className="py-2 pr-3">Volume</th>
                  <th className="py-2">P&amp;L</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((item) => (
                  <tr key={`${item.operationId}-${item.timestamp}`} className="border-b border-border/60">
                    <td className="py-2 pr-3">{formatDateTime(item.timestamp)}</td>
                    <td className="py-2 pr-3">{item.asset || "-"}</td>
                    <td className="py-2 pr-3">{item.market.toUpperCase()}</td>
                    <td className="py-2 pr-3">{formatCurrencyFromCents(item.entryPriceCents)}</td>
                    <td className="py-2 pr-3">{formatCurrencyFromCents(item.exitPriceCents)}</td>
                    <td className="py-2 pr-3">{item.volume}</td>
                    <td className={cn("py-2 font-medium", item.pnlCents >= 0 ? "text-profit" : "text-loss")}>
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
            Pagina {pagination.page} de {pagination.totalPages} • {pagination.total} registros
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
