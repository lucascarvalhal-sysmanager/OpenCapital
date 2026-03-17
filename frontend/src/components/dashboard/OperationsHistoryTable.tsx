import { History, RefreshCw } from "lucide-react";

import { Button } from "../ui/button";
import { Skeleton } from "../ui/skeleton";
import {
  type DashboardHistoryData,
  type DashboardHistoryFilters,
  formatCurrencyFromCents,
  formatDateTime,
  getPeriodLabel,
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

const PERIODS: DashboardHistoryFilters["period"][] = [
  "7d",
  "30d",
  "90d",
  "ytd",
  "all",
];
const MARKETS: Array<DashboardHistoryFilters["market"]> = [
  "all",
  "b3",
  "indice",
  "cripto",
];

const MARKET_LABELS: Record<string, string> = {
  all: "Todos",
  b3: "B3",
  indice: "Indice",
  cripto: "Crypto",
};

function HistorySkeleton() {
  return (
    <section className="space-y-4">
      <div className="flex items-center gap-3">
        <Skeleton className="size-7 rounded-lg" />
        <Skeleton className="h-4 w-44" />
        <div className="h-px flex-1 bg-border/10" />
      </div>
      <div className="flex gap-3">
        <Skeleton className="h-9 w-28 rounded-lg" />
        <Skeleton className="h-9 w-28 rounded-lg" />
        <Skeleton className="h-9 w-28 rounded-lg" />
      </div>
      <Skeleton className="h-64 w-full rounded-xl" />
    </section>
  );
}

export function OperationsHistoryTable({
  data,
  filters,
  isLoading,
  error,
  onFiltersChange,
  onPageChange,
  onRetry,
}: OperationsHistoryTableProps) {
  if (isLoading) return <HistorySkeleton />;

  const pagination = data?.pagination ?? {
    page: 1,
    pageSize: 20,
    total: 0,
    totalPages: 1,
  };
  const currentPage = pagination.page;
  const canPrev = currentPage > 1;
  const canNext = currentPage < pagination.totalPages;

  return (
    <section className="space-y-5">
      {/* Section header */}
      <div className="flex items-center gap-3">
        <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
          <History className="size-3.5 text-primary" />
        </div>
        <h2
          className="text-[15px] tracking-tight text-foreground/80"
        >
          Historico de Operacoes
        </h2>
        <div className="h-px flex-1 bg-gradient-to-r from-border/15 to-transparent" />
        {pagination.total > 0 && (
          <span className="font-mono text-[10px] text-muted-foreground/50">
            {pagination.total} registros
          </span>
        )}
      </div>

      {/* Error state */}
      {error && (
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
      )}

      {!error && (
        <>
          {/* Filters row */}
          <div className="flex flex-wrap items-end gap-4">
            {/* Period */}
            <div className="space-y-1.5">
              <label
                className="text-[9px] font-bold uppercase tracking-[0.15em] text-muted-foreground/50"
                htmlFor="history-period"
              >
                Periodo
              </label>
              <select
                id="history-period"
                className="h-9 rounded-lg border border-border/12 bg-card px-3 font-mono text-[12px] text-foreground/70 outline-none transition-colors focus:border-primary/30"
                value={filters.period}
                onChange={(e) =>
                  onFiltersChange({
                    period: e.target
                      .value as DashboardHistoryFilters["period"],
                  })
                }
              >
                {PERIODS.map((item) => (
                  <option key={item} value={item}>
                    {getPeriodLabel(item)}
                  </option>
                ))}
              </select>
            </div>

            {/* Market */}
            <div className="space-y-1.5">
              <label
                className="text-[9px] font-bold uppercase tracking-[0.15em] text-muted-foreground/50"
                htmlFor="history-market"
              >
                Mercado
              </label>
              <select
                id="history-market"
                className="h-9 rounded-lg border border-border/12 bg-card px-3 font-mono text-[12px] text-foreground/70 outline-none transition-colors focus:border-primary/30"
                value={filters.market}
                onChange={(e) =>
                  onFiltersChange({
                    market: e.target
                      .value as DashboardHistoryFilters["market"],
                  })
                }
              >
                {MARKETS.map((item) => (
                  <option key={item} value={item}>
                    {MARKET_LABELS[item] ?? item.toUpperCase()}
                  </option>
                ))}
              </select>
            </div>

            {/* Asset search */}
            <div className="space-y-1.5">
              <label
                className="text-[9px] font-bold uppercase tracking-[0.15em] text-muted-foreground/50"
                htmlFor="history-asset"
              >
                Ativo
              </label>
              <input
                id="history-asset"
                type="text"
                placeholder="Ex.: PETR4"
                className="h-9 w-32 rounded-lg border border-border/12 bg-card px-3 font-mono text-[12px] text-foreground/70 placeholder:text-muted-foreground/15 outline-none transition-colors focus:border-primary/30"
                value={filters.asset}
                onChange={(e) => onFiltersChange({ asset: e.target.value })}
              />
            </div>
          </div>

          {/* Table or empty */}
          {!data || data.emptyState ? (
            <div className="rounded-xl border border-dashed border-border/15 p-8 text-center">
              <p className="text-data text-muted-foreground/60">
                Sem operacoes neste periodo. Ajuste os filtros para visualizar
                outros resultados.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-border/40">
              <table className="w-full min-w-[760px] text-left">
                <thead>
                  <tr className="border-b border-border/10 bg-card">
                    <th className="px-4 py-2.5 text-[9px] font-bold uppercase tracking-[0.15em] text-muted-foreground/50">
                      Data
                    </th>
                    <th className="px-4 py-2.5 text-[9px] font-bold uppercase tracking-[0.15em] text-muted-foreground/50">
                      Ativo
                    </th>
                    <th className="px-4 py-2.5 text-[9px] font-bold uppercase tracking-[0.15em] text-muted-foreground/50">
                      Mercado
                    </th>
                    <th className="px-4 py-2.5 text-[9px] font-bold uppercase tracking-[0.15em] text-muted-foreground/50">
                      Entrada
                    </th>
                    <th className="px-4 py-2.5 text-[9px] font-bold uppercase tracking-[0.15em] text-muted-foreground/50">
                      Saida
                    </th>
                    <th className="px-4 py-2.5 text-[9px] font-bold uppercase tracking-[0.15em] text-muted-foreground/50">
                      Volume
                    </th>
                    <th className="px-4 py-2.5 text-[9px] font-bold uppercase tracking-[0.15em] text-muted-foreground/50">
                      P&amp;L
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((item, idx) => (
                    <tr
                      key={`${item.operationId || idx}-${item.timestamp}`}
                      className="border-b border-border/6 transition-colors hover:bg-card"
                    >
                      <td className="px-4 py-2.5 font-mono text-[12px] text-muted-foreground/60">
                        {formatDateTime(item.timestamp)}
                      </td>
                      <td className="px-4 py-2.5 text-[12px] font-semibold text-foreground/80">
                        <span className="flex items-center gap-1.5">
                          {item.asset || "-"}
                          {item.source === "pluggy" && (
                            <span className="rounded bg-info/10 px-1 py-[1px] text-[7px] font-bold uppercase tracking-wider text-info/50">
                              Pluggy
                            </span>
                          )}
                        </span>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-[11px] uppercase text-muted-foreground/50">
                        {item.market.toUpperCase()}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-[12px] text-foreground/60">
                        {formatCurrencyFromCents(item.entryPriceCents)}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-[12px] text-foreground/60">
                        {formatCurrencyFromCents(item.exitPriceCents)}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-[12px] text-foreground/60">
                        {item.volume}
                      </td>
                      <td
                        className={cn(
                          "px-4 py-2.5 font-mono text-[12px] font-semibold",
                          item.pnlCents >= 0 ? "text-profit" : "text-loss",
                        )}
                      >
                        {formatCurrencyFromCents(item.pnlCents)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Pagination */}
          {data && !data.emptyState && (
            <div className="flex items-center justify-between">
              <p className="font-mono text-[10px] text-muted-foreground/50">
                Pagina {pagination.page} de {pagination.totalPages}
              </p>
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  disabled={!canPrev}
                  onClick={() => onPageChange(currentPage - 1)}
                  className="rounded-md border border-border/40 px-3 py-1.5 font-mono text-[10px] uppercase tracking-wider text-muted-foreground/50 transition-colors hover:bg-card/80 hover:text-foreground/60 disabled:opacity-30"
                >
                  Anterior
                </button>
                <button
                  type="button"
                  disabled={!canNext}
                  onClick={() => onPageChange(currentPage + 1)}
                  className="rounded-md border border-border/40 px-3 py-1.5 font-mono text-[10px] uppercase tracking-wider text-muted-foreground/50 transition-colors hover:bg-card/80 hover:text-foreground/60 disabled:opacity-30"
                >
                  Proxima
                </button>
              </div>
            </div>
          )}
        </>
      )}
    </section>
  );
}
