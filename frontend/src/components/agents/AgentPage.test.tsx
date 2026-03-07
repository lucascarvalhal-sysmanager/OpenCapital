import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentPage } from "./AgentPage";

describe("AgentPage", () => {
  it("renderiza detalhe do agente", () => {
    const html = renderToStaticMarkup(
      <AgentPage
        isLoading={false}
        error={null}
        onRetryEngineCheck={() => {}}
        agent={{
          id: "agent-1",
          name: "News IA",
          description: "Noticias",
          type: "news",
          markets: ["B3"],
          status: "active",
          config: { janela: "5m" },
        }}
      />
    );

    expect(html).toContain("News IA");
    expect(html).toContain("Interacao e feedback");
    expect(html).toContain("janela");
    expect(html).toContain("Feedback da recomendacao");
    expect(html).not.toContain("Tentar novamente");
  });

  it("renderiza fallback quando agente nao existe", () => {
    const html = renderToStaticMarkup(
      <AgentPage isLoading={false} error={null} agent={null} />
    );

    expect(html).toContain("Agente nao encontrado");
  });

  it("renderiza fallback de indisponibilidade do engine", () => {
    const html = renderToStaticMarkup(
      <AgentPage
        isLoading={false}
        error={null}
        isEngineUnavailable
        onRetryEngineCheck={() => {}}
        agent={{
          id: "agent-1",
          name: "News IA",
          description: "Noticias",
          type: "news",
          markets: ["B3"],
          status: "active",
          config: {},
        }}
      />
    );

    expect(html).toContain("Agente temporariamente indisponivel");
    expect(html).toContain("Tentar novamente");
    expect(html).toContain("Enviar feedback");
  });
});
