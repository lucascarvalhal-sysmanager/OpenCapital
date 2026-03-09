import { describe, expect, it } from "vitest";

import { mergeWithVisual } from "./agent-catalog";
import type { AgentFromAPI } from "./agent-catalog";

const mockAgent: AgentFromAPI = {
  id: "agent-1",
  name: "Noticias",
  slug: "news",
  tagline: "Noticias do mercado",
  description: "Resumo diario",
  features: ["Resumo"],
  ctaText: "Ver noticias",
  icon: "newspaper",
  color: "info",
  status: "active",
  available: true,
};

describe("agent-catalog", () => {
  it("mergeWithVisual resolve icone e cor da API", () => {
    const merged = mergeWithVisual(mockAgent);

    expect(merged.name).toBe("Noticias");
    expect(merged.Icon).toBeDefined();
    expect(merged.colorClasses.text).toBe("text-info");
    expect(merged.colorClasses.bg).toBe("bg-info/10");
  });

  it("mergeWithVisual usa defaults para icon/color vazios", () => {
    const agent: AgentFromAPI = { ...mockAgent, icon: "", color: "" };
    const merged = mergeWithVisual(agent);

    expect(merged.Icon).toBeDefined();
    expect(merged.colorClasses.text).toBe("text-primary");
  });

  it("image-analysis suporta imagem", () => {
    const agent: AgentFromAPI = { ...mockAgent, slug: "image-analysis" };
    const merged = mergeWithVisual(agent);

    expect(merged.supportsImage).toBe(true);
  });

  it("print-and-trade suporta imagem", () => {
    const agent: AgentFromAPI = { ...mockAgent, slug: "print-and-trade" };
    const merged = mergeWithVisual(agent);

    expect(merged.supportsImage).toBe(true);
    expect(merged.inputPlaceholder).toContain("print");
  });

  it("outros slugs nao suportam imagem", () => {
    const merged = mergeWithVisual(mockAgent);

    expect(merged.supportsImage).toBe(false);
  });
});
