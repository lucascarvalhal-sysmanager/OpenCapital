import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentRegistryTable } from "./AgentRegistryTable";

const sampleAgent = {
  id: "agent-1",
  name: "News IA",
  slug: "news-ia",
  tagline: "Analise de noticias",
  description: "Agente para analise automatica de noticias financeiras",
  features: ["Sentimento"],
  ctaText: "Iniciar conversa",
  icon: "newspaper",
  color: "info",
  status: "active" as const,
  runtimeEndpoint: "https://news.run.app",
  available: true,
  updatedAt: "2026-03-07T00:00:00+00:00",
  createdBy: "admin-1",
};

describe("AgentRegistryTable", () => {
  it("renderiza agentes cadastrados", () => {
    const html = renderToStaticMarkup(
      <AgentRegistryTable
        agents={[sampleAgent]}
        onEdit={() => {}}
        onDelete={() => {}}
      />,
    );

    expect(html).toContain("Agentes cadastrados");
    expect(html).toContain("News IA");
    expect(html).toContain("Analise de noticias");
    expect(html).toContain("news-ia");
    expect(html).toContain("Disponivel");
    expect(html).toContain("Ativo");
  });

  it("mostra agente indisponivel quando sem endpoint", () => {
    const unavailable = { ...sampleAgent, runtimeEndpoint: "", available: false };
    const html = renderToStaticMarkup(
      <AgentRegistryTable
        agents={[unavailable]}
        onEdit={() => {}}
        onDelete={() => {}}
      />,
    );

    expect(html).toContain("Indisponivel");
  });

  it("mostra agente inativo", () => {
    const inactive = { ...sampleAgent, status: "inactive" as const };
    const html = renderToStaticMarkup(
      <AgentRegistryTable
        agents={[inactive]}
        onEdit={() => {}}
        onDelete={() => {}}
      />,
    );

    expect(html).toContain("Inativo");
  });

  it("renderiza estado vazio quando nenhum agente cadastrado", () => {
    const html = renderToStaticMarkup(
      <AgentRegistryTable
        agents={[]}
        onEdit={() => {}}
        onDelete={() => {}}
      />,
    );

    expect(html).toContain("Nenhum agente cadastrado");
  });
});
