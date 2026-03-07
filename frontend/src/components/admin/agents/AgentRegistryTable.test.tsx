import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentRegistryTable } from "./AgentRegistryTable";

describe("AgentRegistryTable", () => {
  it("renderiza agentes cadastrados", () => {
    const html = renderToStaticMarkup(
      <AgentRegistryTable
        agents={[
          {
            id: "agent-1",
            name: "Scalper IA",
            description: "desc",
            type: "scalper",
            markets: ["B3"],
            status: "active",
            engine_endpoint: "projects/a/locations/us/reasoningEngines/1",
            config: {},
          },
        ]}
        search=""
        filterType=""
        onSearchChange={() => {}}
        onFilterTypeChange={() => {}}
        onEdit={() => {}}
        onToggleStatus={() => {}}
        onDelete={() => {}}
      />
    );

    expect(html).toContain("Agentes cadastrados");
    expect(html).toContain("Scalper IA");
    expect(html).toContain("Desativar");
  });
});
