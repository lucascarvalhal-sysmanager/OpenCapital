import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentCard } from "./AgentCard";

const baseAgent = {
  id: "agent-1",
  name: "News IA",
  description: "Noticias em tempo real",
  type: "news",
  markets: ["B3", "cripto"],
  status: "active" as const,
};

describe("AgentCard", () => {
  it("renderiza campos principais", () => {
    const html = renderToStaticMarkup(<AgentCard agent={baseAgent} href="/agents/agent-1" />);

    expect(html).toContain("News IA");
    expect(html).toContain("Noticias em tempo real");
    expect(html).toContain("B3");
    expect(html).toContain("cripto");
    expect(html).toContain("ATIVO");
  });

  it("destaca agente inativo", () => {
    const html = renderToStaticMarkup(
      <AgentCard
        agent={{ ...baseAgent, status: "inactive" }}
        href="/agents/agent-1"
      />
    );

    expect(html).toContain("INATIVO");
    expect(html).toContain("opacity-70");
  });
});
