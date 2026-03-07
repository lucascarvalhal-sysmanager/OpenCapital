import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { OperationsHistoryTable } from "./OperationsHistoryTable";

describe("OperationsHistoryTable", () => {
  const baseFilters = {
    period: "30d" as const,
    market: "all" as const,
    asset: ""
  };

  it("renderiza skeleton durante loading", () => {
    const html = renderToStaticMarkup(
      <OperationsHistoryTable
        data={null}
        filters={baseFilters}
        isLoading
        error={null}
        onFiltersChange={() => undefined}
        onPageChange={() => undefined}
        onRetry={() => undefined}
      />
    );

    expect(html).toContain("data-slot=\"skeleton\"");
  });

  it("renderiza estado vazio orientativo", () => {
    const html = renderToStaticMarkup(
      <OperationsHistoryTable
        data={{
          items: [],
          filters: baseFilters,
          pagination: { page: 1, pageSize: 20, total: 0, totalPages: 1 },
          emptyState: true,
          updatedAt: "2026-03-07T00:00:00+00:00"
        }}
        filters={baseFilters}
        isLoading={false}
        error={null}
        onFiltersChange={() => undefined}
        onPageChange={() => undefined}
        onRetry={() => undefined}
      />
    );

    expect(html).toContain("Sem operacoes neste periodo");
  });

  it("renderiza tabela com dados e classes de pnl", () => {
    const html = renderToStaticMarkup(
      <OperationsHistoryTable
        data={{
          items: [
            {
              operationId: "op-1",
              timestamp: "2026-03-07T10:00:00+00:00",
              asset: "PETR4",
              market: "b3",
              entryPriceCents: 10000,
              exitPriceCents: 10500,
              volume: 10,
              pnlCents: 500
            },
            {
              operationId: "op-2",
              timestamp: "2026-03-06T10:00:00+00:00",
              asset: "BTCUSDT",
              market: "cripto",
              entryPriceCents: 20000,
              exitPriceCents: 19000,
              volume: 1,
              pnlCents: -1000
            }
          ],
          filters: baseFilters,
          pagination: { page: 1, pageSize: 20, total: 2, totalPages: 1 },
          emptyState: false,
          updatedAt: "2026-03-07T00:00:00+00:00"
        }}
        filters={baseFilters}
        isLoading={false}
        error={null}
        onFiltersChange={() => undefined}
        onPageChange={() => undefined}
        onRetry={() => undefined}
      />
    );

    expect(html).toContain("Historico de Operacoes");
    expect(html).toContain("PETR4");
    expect(html).toContain("BTCUSDT");
    expect(html).toContain("text-profit");
    expect(html).toContain("text-loss");
    expect(html).toContain("Pagina");
    expect(html).toContain(">1<");
    expect(html).toContain("registros");
  });
});
