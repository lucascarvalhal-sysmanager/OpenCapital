import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentFormDialog } from "./AgentFormDialog";

describe("AgentFormDialog", () => {
  it("renderiza formulario quando aberto com novos campos", () => {
    const html = renderToStaticMarkup(
      <AgentFormDialog open mode="create" onClose={() => {}} onSubmit={() => {}} />
    );

    expect(html).toContain("Novo agente");
    expect(html).toContain("Salvar agente");
    expect(html).toContain("Config (JSON)");
    expect(html).toContain("Runtime endpoint");
    expect(html).toContain("Modo de interacao");
    expect(html).toContain("Modo de transporte");
    expect(html).toContain("Modo de resultado");
    expect(html).toContain("Input Schema");
    expect(html).toContain("Suporta sessao");
  });

  it("esconde campo sessao quando modo action no edit", () => {
    const html = renderToStaticMarkup(
      <AgentFormDialog
        open
        mode="edit"
        initialAgent={{
          id: "agent-1",
          name: "Test",
          description: "desc",
          type: "scalper",
          markets: ["B3"],
          status: "active",
          runtimeEndpoint: "https://agent.run.app",
          interactionMode: "action",
          transportMode: "request_response",
          resultMode: "markdown",
          rendererKey: null,
          supportsSession: false,
          inputSchema: null,
          config: {},
        }}
        onClose={() => {}}
        onSubmit={() => {}}
      />
    );

    expect(html).toContain("Editar agente");
    expect(html).not.toContain("Suporta sessao");
  });

  it("mostra renderer key quando resultMode structured_json", () => {
    const html = renderToStaticMarkup(
      <AgentFormDialog
        open
        mode="edit"
        initialAgent={{
          id: "agent-1",
          name: "Test",
          description: "desc",
          type: "scalper",
          markets: ["B3"],
          status: "active",
          runtimeEndpoint: "https://agent.run.app",
          interactionMode: "action",
          transportMode: "request_response",
          resultMode: "structured_json",
          rendererKey: "my-card",
          supportsSession: false,
          inputSchema: null,
          config: {},
        }}
        onClose={() => {}}
        onSubmit={() => {}}
      />
    );

    expect(html).toContain("Renderer key");
  });
});
