import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { PerformanceDashboard } from "./PerformanceDashboard";

describe("PerformanceDashboard", () => {
  it("renderiza skeleton durante loading", () => {
    const html = renderToStaticMarkup(
      <PerformanceDashboard
        data={null}
        period="30d"
        isLoading
        error={null}
        isSlowLoad={false}
        onPeriodChange={() => undefined}
        onRetry={() => undefined}
      />
    );

    expect(html).toContain("data-slot=\"skeleton\"");
  });

  it("renderiza estado vazio orientativo", () => {
    const html = renderToStaticMarkup(
      <PerformanceDashboard
        data={{
          kpis: {
            totalReturnPct: 0,
            vsCdiMultiple: 0,
            currentBalanceCents: 10_000_000
          },
          series: [],
          period: "30d",
          emptyState: true,
          updatedAt: "2026-03-07T00:00:00+00:00",
          pluggyBalanceCents: null,
          lastPluggySyncAt: null
        }}
        period="30d"
        isLoading={false}
        error={null}
        isSlowLoad={false}
        onPeriodChange={() => undefined}
        onRetry={() => undefined}
      />
    );

    expect(html).toContain("Ainda nao encontramos operacoes");
    expect(html).toContain("Todos");
  });

  it("renderiza kpis e grafico no estado pronto", () => {
    const html = renderToStaticMarkup(
      <PerformanceDashboard
        data={{
          kpis: {
            totalReturnPct: 3.4,
            vsCdiMultiple: 1.5,
            currentBalanceCents: 10_340_000
          },
          series: [
            { date: "2026-03-01", portfolioReturnPct: 1, cdiReturnPct: 0.2 },
            { date: "2026-03-02", portfolioReturnPct: 2, cdiReturnPct: 0.3 },
            { date: "2026-03-03", portfolioReturnPct: 3.4, cdiReturnPct: 0.4 }
          ],
          period: "30d",
          emptyState: false,
          updatedAt: "2026-03-07T00:00:00+00:00",
          pluggyBalanceCents: null,
          lastPluggySyncAt: null
        }}
        period="30d"
        isLoading={false}
        error={null}
        isSlowLoad={false}
        onPeriodChange={() => undefined}
        onRetry={() => undefined}
      />
    );

    expect(html).toContain("Rentabilidade total");
    expect(html).toContain("vs CDI");
    expect(html).toContain("Saldo atual");
    expect(html).toContain("svg");
  });
});
