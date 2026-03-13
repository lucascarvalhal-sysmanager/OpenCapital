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

  it("renderiza metricas zeradas quando acertividade nao esta disponivel", () => {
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

    // Always shows metric structure even with no data
    expect(html).toContain("Acertividade dos Agentes");
    expect(html).toContain("Taxa de acerto geral");
    expect(html).toContain("Analisadas");
    expect(html).toContain("Acertos");
    expect(html).toContain("Coletando dados");
  });

  it("renderiza taxa e metricas quando acertividade esta disponivel", () => {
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
    expect(html).toContain("Analisadas");
    expect(html).toContain("3");
    expect(html).toContain("Acertos");
    expect(html).toContain("2"); // Math.round(3 * 66.6667 / 100) = 2
    expect(html).toContain("recomendacoes");
  });

  it("renderiza indicador de alta confianca para amostra grande", () => {
    const html = renderToStaticMarkup(
      <AgentAccuracyCard
        data={{
          accuracyAvailable: true,
          accuracyRatePct: 75.0,
          accuracySampleSize: 60,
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

    expect(html).toContain("Alta confianca");
    expect(html).toContain("75.00%");
  });
});
