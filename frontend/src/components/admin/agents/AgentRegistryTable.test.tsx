import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentRegistryTable } from "./AgentRegistryTable";

const sampleAgent = {
  id: "agent-1",
  name: "Scalper IA",
  description: "desc",
  type: "scalper",
  markets: ["B3" as const],
  status: "active" as const,
  runtimeEndpoint: "https://agent.run.app",
  interactionMode: "conversation" as const,
  transportMode: "request_response" as const,
  resultMode: "markdown" as const,
  rendererKey: null,
  supportsSession: true,
  inputSchema: null,
  config: {},
};

describe("AgentRegistryTable", () => {
  it("renderiza agentes cadastrados com badges de modo", () => {
    const html = renderToStaticMarkup(
      <AgentRegistryTable
        agents={[sampleAgent]}
        search=""
        filterType=""
        filterInteractionMode=""
        onSearchChange={() => {}}
        onFilterTypeChange={() => {}}
        onFilterInteractionModeChange={() => {}}
        onEdit={() => {}}
        onToggleStatus={() => {}}
        onDelete={() => {}}
      />
    );

    expect(html).toContain("Agentes cadastrados");
    expect(html).toContain("Scalper IA");
    expect(html).toContain("conversation");
    expect(html).toContain("request_response");
    expect(html).toContain("Desativar");
    expect(html).toContain("Todos os modos");
  });

  it("renderiza badge action para agente action", () => {
    const html = renderToStaticMarkup(
      <AgentRegistryTable
        agents={[{ ...sampleAgent, interactionMode: "action", transportMode: "request_response" }]}
        search=""
        filterType=""
        filterInteractionMode=""
        onSearchChange={() => {}}
        onFilterTypeChange={() => {}}
        onFilterInteractionModeChange={() => {}}
        onEdit={() => {}}
        onToggleStatus={() => {}}
        onDelete={() => {}}
      />
    );

    expect(html).toContain("action");
  });
});
