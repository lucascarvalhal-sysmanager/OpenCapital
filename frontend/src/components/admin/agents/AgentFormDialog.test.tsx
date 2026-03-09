import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentFormDialog } from "./AgentFormDialog";

describe("AgentFormDialog", () => {
  it("renderiza formulario de criacao com todos os campos", () => {
    const html = renderToStaticMarkup(
      <AgentFormDialog open mode="create" onClose={() => {}} onSubmit={() => {}} />,
    );

    expect(html).toContain("Novo agente");
    expect(html).toContain("Salvar agente");
    expect(html).toContain("Nome");
    expect(html).toContain("Slug");
    expect(html).toContain("Tagline");
    expect(html).toContain("Descricao");
    expect(html).toContain("Features");
    expect(html).toContain("Status");
    expect(html).toContain("URL do endpoint");
  });

  it("renderiza formulario de edicao com titulo correto", () => {
    const html = renderToStaticMarkup(
      <AgentFormDialog
        open
        mode="edit"
        initialAgent={{
          id: "agent-1",
          name: "News IA",
          slug: "news-ia",
          tagline: "Analise de noticias",
          description: "Agente para analise automatica",
          features: ["Sentimento", "Resumo"],
          ctaText: "Iniciar conversa",
          icon: "newspaper",
          color: "info",
          status: "active",
          runtimeEndpoint: "https://news.run.app",
          available: true,
        }}
        onClose={() => {}}
        onSubmit={() => {}}
      />,
    );

    expect(html).toContain("Editar agente");
    expect(html).toContain("Atualize os dados do agente");
    expect(html).toContain("Salvar agente");
  });

  it("nao renderiza nada quando fechado", () => {
    const html = renderToStaticMarkup(
      <AgentFormDialog open={false} mode="create" onClose={() => {}} onSubmit={() => {}} />,
    );

    expect(html).toBe("");
  });
});
