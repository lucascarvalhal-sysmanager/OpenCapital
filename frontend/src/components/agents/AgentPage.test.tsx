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
    expect(html).toContain("Noticias");
    expect(html).toContain("B3");
    expect(html).toContain("Ativo");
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

    expect(html).toContain("temporariamente indisponivel");
    expect(html).toContain("Tentar novamente");
  });

  it("renderiza feedback quando recommendationId presente", () => {
    const html = renderToStaticMarkup(
      <AgentPage
        isLoading={false}
        error={null}
        recommendationId="rec-123"
        onSubmitFeedback={() => {}}
        onFeedbackRatingChange={() => {}}
        onFeedbackCommentChange={() => {}}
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

    expect(html).toContain("Essa resposta foi util?");
    expect(html).toContain("Enviar");
  });

  it("renderiza erro de carregamento", () => {
    const html = renderToStaticMarkup(
      <AgentPage isLoading={false} error="Falha na rede" agent={null} />
    );

    expect(html).toContain("Erro ao carregar agente");
    expect(html).toContain("Falha na rede");
  });
});
