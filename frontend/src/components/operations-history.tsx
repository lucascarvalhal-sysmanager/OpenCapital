"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import {
  getTraderOperations,
  getTraderOperationsCsv,
  type OperationItem,
  type OperationsQuery,
} from "@/lib/operations";

const DEFAULT_PAGE_SIZE = 10;

function formatCurrency(value: number): string {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
    maximumFractionDigits: 2,
  }).format(value);
}

function formatDate(value: string): string {
  return new Date(value).toLocaleString("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
  });
}

function buildNextSort(
  currentBy: "date" | "asset" | "market" | "result",
  currentOrder: "asc" | "desc",
  clicked: "date" | "asset" | "market" | "result"
): { sortBy: "date" | "asset" | "market" | "result"; sortOrder: "asc" | "desc" } {
  if (currentBy !== clicked) {
    return { sortBy: clicked, sortOrder: "asc" };
  }
  return {
    sortBy: clicked,
    sortOrder: currentOrder === "asc" ? "desc" : "asc",
  };
}

export function OperationsHistory() {
  const [filtersForm, setFiltersForm] = useState({
    startDate: "",
    endDate: "",
    asset: "",
    market: "" as "" | "b3" | "indice" | "cripto",
    result: "" as "" | "lucro" | "prejuizo",
  });
  const [queryState, setQueryState] = useState<Required<OperationsQuery>>({
    startDate: "",
    endDate: "",
    asset: "",
    market: "",
    result: "",
    sortBy: "date",
    sortOrder: "desc",
    page: 1,
    pageSize: DEFAULT_PAGE_SIZE,
  });

  const dataQuery = useQuery({
    queryKey: ["trader-operations", queryState],
    queryFn: () => getTraderOperations(queryState),
  });

  const activeQuery = useMemo(
    () => ({
      ...queryState,
      startDate: queryState.startDate || undefined,
      endDate: queryState.endDate || undefined,
      asset: queryState.asset || undefined,
      market: (queryState.market || undefined) as OperationsQuery["market"],
      result: (queryState.result || undefined) as OperationsQuery["result"],
    }),
    [queryState]
  );

  const onApplyFilters = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setQueryState((prev) => ({
      ...prev,
      startDate: filtersForm.startDate,
      endDate: filtersForm.endDate,
      asset: filtersForm.asset.trim(),
      market: filtersForm.market,
      result: filtersForm.result,
      page: 1,
    }));
  };

  const onSort = (column: "date" | "asset" | "market" | "result") => {
    setQueryState((prev) => ({
      ...prev,
      ...buildNextSort(prev.sortBy, prev.sortOrder, column),
      page: 1,
    }));
  };

  const onExportCsv = async () => {
    const csv = await getTraderOperationsCsv(activeQuery);
    const blob = new Blob([csv.content], { type: csv.contentType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = csv.fileName;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (dataQuery.isLoading) {
    return (
      <section className="rounded-lg border border-border bg-card p-4">
        <h1 className="text-2xl font-semibold">Historico de Operacoes</h1>
        <p className="mt-2 text-sm text-muted-foreground">Carregando historico...</p>
      </section>
    );
  }

  if (dataQuery.isError || !dataQuery.data) {
    return (
      <section className="rounded-lg border border-border bg-card p-4">
        <h1 className="text-2xl font-semibold">Historico de Operacoes</h1>
        <p role="alert" className="mt-2 text-sm text-destructive">
          Nao foi possivel carregar o historico.
        </p>
      </section>
    );
  }

  const rows = dataQuery.data.items;
  const currentPage = dataQuery.data.page;
  const totalPages = dataQuery.data.totalPages;

  return (
    <section className="rounded-lg border border-border bg-card p-4">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-2xl font-semibold">Historico de Operacoes</h1>
        <Button onClick={onExportCsv}>Exportar CSV</Button>
      </div>

      <form className="grid gap-2 sm:grid-cols-2 lg:grid-cols-5" onSubmit={onApplyFilters}>
        <label className="flex flex-col gap-1 text-sm">
          Data inicial
          <input
            className="rounded border border-border bg-background px-2 py-1"
            type="date"
            value={filtersForm.startDate}
            onChange={(e) => setFiltersForm((prev) => ({ ...prev, startDate: e.target.value }))}
          />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Data final
          <input
            className="rounded border border-border bg-background px-2 py-1"
            type="date"
            value={filtersForm.endDate}
            onChange={(e) => setFiltersForm((prev) => ({ ...prev, endDate: e.target.value }))}
          />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Ativo
          <input
            className="rounded border border-border bg-background px-2 py-1"
            type="text"
            placeholder="PETR4"
            value={filtersForm.asset}
            onChange={(e) => setFiltersForm((prev) => ({ ...prev, asset: e.target.value }))}
          />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Mercado
          <select
            className="rounded border border-border bg-background px-2 py-1"
            value={filtersForm.market}
            onChange={(e) =>
              setFiltersForm((prev) => ({
                ...prev,
                market: e.target.value as "" | "b3" | "indice" | "cripto",
              }))
            }
          >
            <option value="">Todos</option>
            <option value="b3">B3</option>
            <option value="indice">Indice</option>
            <option value="cripto">Cripto</option>
          </select>
        </label>
        <div className="flex items-end gap-2">
          <label className="flex w-full flex-col gap-1 text-sm">
            Resultado
            <select
              className="rounded border border-border bg-background px-2 py-1"
              value={filtersForm.result}
              onChange={(e) =>
                setFiltersForm((prev) => ({
                  ...prev,
                  result: e.target.value as "" | "lucro" | "prejuizo",
                }))
              }
            >
              <option value="">Todos</option>
              <option value="lucro">Lucro</option>
              <option value="prejuizo">Prejuizo</option>
            </select>
          </label>
          <Button type="submit" variant="outline">
            Filtrar
          </Button>
        </div>
      </form>

      <div className="mt-4 overflow-x-auto">
        <table className="w-full border-collapse" role="table">
          <caption className="sr-only">Tabela de operacoes do trader</caption>
          <thead>
            <tr className="border-b border-border text-left">
              <th scope="col" className="px-2 py-2">
                <button type="button" onClick={() => onSort("date")} className="underline-offset-2 hover:underline">
                  Data
                </button>
              </th>
              <th scope="col" className="px-2 py-2">
                <button
                  type="button"
                  onClick={() => onSort("asset")}
                  className="underline-offset-2 hover:underline"
                >
                  Ativo
                </button>
              </th>
              <th scope="col" className="px-2 py-2">
                <button
                  type="button"
                  onClick={() => onSort("market")}
                  className="underline-offset-2 hover:underline"
                >
                  Mercado
                </button>
              </th>
              <th scope="col" className="px-2 py-2">
                Tipo
              </th>
              <th scope="col" className="px-2 py-2">
                Entrada
              </th>
              <th scope="col" className="px-2 py-2">
                Saida
              </th>
              <th scope="col" className="px-2 py-2">
                <button
                  type="button"
                  onClick={() => onSort("result")}
                  className="underline-offset-2 hover:underline"
                >
                  Resultado
                </button>
              </th>
              <th scope="col" className="px-2 py-2">
                Agente
              </th>
              <th scope="col" className="px-2 py-2">
                Recomendacao
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={9} className="px-2 py-3 text-sm text-muted-foreground">
                  Nenhuma operacao encontrada para os filtros aplicados.
                </td>
              </tr>
            ) : (
              rows.map((row: OperationItem) => (
                <tr key={row.id} className="border-b border-border/60">
                  <td className="px-2 py-2">{formatDate(row.date)}</td>
                  <td className="px-2 py-2">{row.asset}</td>
                  <td className="px-2 py-2">{row.market.toUpperCase()}</td>
                  <td className="px-2 py-2">{row.type}</td>
                  <td className="px-2 py-2">{formatCurrency(row.entry)}</td>
                  <td className="px-2 py-2">{formatCurrency(row.exit)}</td>
                  <td className="px-2 py-2">{formatCurrency(row.result)}</td>
                  <td className="px-2 py-2">{row.agentResponsible ?? "-"}</td>
                  <td className="px-2 py-2">{row.agentRecommendation ?? "-"}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="mt-4 flex items-center justify-between">
        <p className="text-sm text-muted-foreground">
          Pagina {currentPage} de {totalPages} ({dataQuery.data.total} operacoes)
        </p>
        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={() => setQueryState((prev) => ({ ...prev, page: Math.max(1, prev.page - 1) }))}
            disabled={currentPage <= 1}
          >
            Anterior
          </Button>
          <Button
            variant="outline"
            onClick={() =>
              setQueryState((prev) => ({ ...prev, page: Math.min(totalPages, prev.page + 1) }))
            }
            disabled={currentPage >= totalPages}
          >
            Proxima
          </Button>
        </div>
      </div>
    </section>
  );
}
