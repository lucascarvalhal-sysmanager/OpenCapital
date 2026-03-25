import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentAccuracyCard } from "./AgentAccuracyCard";

const baseData = {
  accuracyFormulaHint: "acertos / (acertos + erros) * 100",
  lastDataUpdateAt: null,
  staleData: false,
  staleThresholdHours: 24,
  fallbackMessage: null,
  updatedAt: "2026-03-07T00:00:00+00:00",
};

describe("AgentAccuracyCard", () => {
  it("renderiza skeleton durante loading", () => {
    const html = renderToStaticMarkup(
      <AgentAccuracyCard data={null} isLoading error={null} onRetry={() => undefined} />
    );
    expect(html).toContain('data-slot="skeleton"');
  });

  it("renderiza metricas zeradas quando nao ha dados", () => {
    const html = renderToStaticMarkup(
      <AgentAccuracyCard
        data={{
          ...baseData,
          accuracyAvailable: false,
          accuracyRatePct: null,
          accuracySampleSize: 0,
          successRatePct: null,
          totalCalls: 0,
          totalResults: 0,
          fallbackMessage: "Disponivel quando agentes estiverem operacionais",
        }}
        isLoading={false}
        error={null}
        onRetry={() => undefined}
      />
    );

    expect(html).toContain("Agentes de IA");
    expect(html).toContain("Chamadas");
    expect(html).toContain("Resultados");
    expect(html).toContain("Acertos");
    expect(html).toContain("Coletando dados");
  });

  it("renderiza taxa de sucesso e metricas com dados reais", () => {
    const html = renderToStaticMarkup(
      <AgentAccuracyCard
        data={{
          ...baseData,
          accuracyAvailable: true,
          accuracyRatePct: 66.67,
          accuracySampleSize: 6,
          successRatePct: 95.5,
          totalCalls: 200,
          totalResults: 50,
        }}
        isLoading={false}
        error={null}
        onRetry={() => undefined}
      />
    );

    expect(html).toContain("95.50%");
    expect(html).toContain("200");
    expect(html).toContain("50");
    expect(html).toContain("4"); // Math.round(6 * 66.67 / 100) = 4
    expect(html).toContain("66.67% assertividade");
  });

  it("renderiza alta confianca para muitas chamadas", () => {
    const html = renderToStaticMarkup(
      <AgentAccuracyCard
        data={{
          ...baseData,
          accuracyAvailable: true,
          accuracyRatePct: 75.0,
          accuracySampleSize: 20,
          successRatePct: 98.0,
          totalCalls: 500,
          totalResults: 100,
        }}
        isLoading={false}
        error={null}
        onRetry={() => undefined}
      />
    );

    expect(html).toContain("Alta confianca");
    expect(html).toContain("98.00%");
  });
});
