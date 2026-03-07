import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentPage } from "./AgentPage";

describe("AgentPage", () => {
  it("renderiza detalhe do agente", () => {
    const html = renderToStaticMarkup(
      <AgentPage
        isLoading={false}
        error={null}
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
    expect(html).toContain("Interacao em breve");
    expect(html).toContain("janela");
  });

  it("renderiza fallback quando agente nao existe", () => {
    const html = renderToStaticMarkup(
      <AgentPage isLoading={false} error={null} agent={null} />
    );

    expect(html).toContain("Agente nao encontrado");
  });
});
