import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentAccuracyCard } from "./AgentAccuracyCard";

describe("AgentAccuracyCard", () => {
  it("renderiza skeleton durante loading", () => {
    const html = renderToStaticMarkup(
      <AgentAccuracyCard data={null} isLoading error={null} onRetry={() => undefined} />
    );

    expect(html).toContain('data-slot="skeleton"');
  });

  it("renderiza fallback quando acertividade nao esta disponivel", () => {
    const html = renderToStaticMarkup(
      <AgentAccuracyCard
        data={{
          accuracyAvailable: false,
          accuracyRatePct: null,
          accuracySampleSize: 0,
          accuracyFormulaHint: "acertos / recomendacoes_com_resultado * 100",
          lastDataUpdateAt: null,
          staleData: false,
          staleThresholdHours: 24,
          fallbackMessage: "Disponivel quando agentes estiverem operacionais",
          updatedAt: "2026-03-07T00:00:00+00:00"
        }}
        isLoading={false}
        error={null}
        onRetry={() => undefined}
      />
    );

    expect(html).toContain("Disponivel quando agentes estiverem operacionais");
  });

  it("renderiza taxa e tooltip quando acertividade esta disponivel", () => {
    const html = renderToStaticMarkup(
      <AgentAccuracyCard
        data={{
          accuracyAvailable: true,
          accuracyRatePct: 66.6667,
          accuracySampleSize: 3,
          accuracyFormulaHint: "acertos / recomendacoes_com_resultado * 100",
          lastDataUpdateAt: "2026-03-07T10:00:00+00:00",
          staleData: false,
          staleThresholdHours: 24,
          fallbackMessage: null,
          updatedAt: "2026-03-07T10:10:00+00:00"
        }}
        isLoading={false}
        error={null}
        onRetry={() => undefined}
      />
    );

    expect(html).toContain("66.67%");
    expect(html).toContain("Base de");
    expect(html).toContain("3");
    expect(html).toContain("recomendacoes com resultado");
    expect(html).toContain("Como calculamos");
  });
});
