import { describe, expect, it } from "vitest";

import { applyRealtimePayload, createHistoryQueryString, getAccuracyStatusPath } from "./use-dashboard";

describe("use-dashboard helpers", () => {
  it("ignora snapshot de periodo diferente", () => {
    const current = {
      kpis: {
        totalReturnPct: 1.2,
        vsCdiMultiple: 1.1,
        currentBalanceCents: 10_120_000
      },
      series: [{ date: "2026-03-01", portfolioReturnPct: 1.2, cdiReturnPct: 0.2 }],
      period: "30d" as const,
      emptyState: false,
      updatedAt: "2026-03-07T00:00:00+00:00",
      pluggyBalanceCents: null,
      lastPluggySyncAt: null,
    };

    const updated = applyRealtimePayload(current, {
      period: "7d",
      latest_point: {
        date: "2026-03-02",
        portfolio_return_pct: 1.5,
        cdi_return_pct: 0.3
      }
    });

    expect(updated).toEqual(current);
  });

  it("aplica snapshot de mesmo periodo e atualiza serie", () => {
    const current = {
      kpis: {
        totalReturnPct: 1.2,
        vsCdiMultiple: 1.1,
        currentBalanceCents: 10_120_000
      },
      series: [{ date: "2026-03-01", portfolioReturnPct: 1.2, cdiReturnPct: 0.2 }],
      period: "30d" as const,
      emptyState: false,
      updatedAt: "2026-03-07T00:00:00+00:00",
      pluggyBalanceCents: null,
      lastPluggySyncAt: null,
    };

    const updated = applyRealtimePayload(current, {
      period: "30d",
      kpis: {
        total_return_pct: 1.5,
        vs_cdi_multiple: 1.2,
        current_balance_cents: 10_150_000
      },
      latest_point: {
        date: "2026-03-02",
        portfolio_return_pct: 1.5,
        cdi_return_pct: 0.3
      },
      updated_at: "2026-03-07T00:01:00+00:00"
    });

    expect(updated.kpis.totalReturnPct).toBe(1.5);
    expect(updated.kpis.vsCdiMultiple).toBe(1.2);
    expect(updated.kpis.currentBalanceCents).toBe(10_150_000);
    expect(updated.series).toHaveLength(2);
    expect(updated.series[1]).toEqual({
      date: "2026-03-02",
      portfolioReturnPct: 1.5,
      cdiReturnPct: 0.3
    });
    expect(updated.updatedAt).toBe("2026-03-07T00:01:00+00:00");
  });

  it("monta query de historico com filtros e paginacao", () => {
    const query = createHistoryQueryString(
      {
        period: "90d",
        market: "b3",
        asset: " PETR4 "
      },
      3
    );

    expect(query).toContain("period=90d");
    expect(query).toContain("market=b3");
    expect(query).toContain("asset=PETR4");
    expect(query).toContain("page=3");
    expect(query).toContain("page_size=20");
  });

  it("remove filtros opcionais vazios da query de historico", () => {
    const query = createHistoryQueryString(
      {
        period: "30d",
        market: "all",
        asset: "   "
      },
      1
    );

    expect(query).toContain("period=30d");
    expect(query).not.toContain("market=");
    expect(query).not.toContain("asset=");
  });

  it("usa endpoint dedicado para assertividade e status", () => {
    expect(getAccuracyStatusPath()).toBe("/api/v1/dashboard/accuracy-status");
  });
});
