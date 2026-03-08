import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentFormDialog } from "./AgentFormDialog";

describe("AgentFormDialog", () => {
  it("renderiza formulario quando aberto", () => {
    const html = renderToStaticMarkup(
      <AgentFormDialog open mode="create" onClose={() => {}} onSubmit={() => {}} />
    );

    expect(html).toContain("Novo agente");
    expect(html).toContain("Salvar agente");
    expect(html).toContain("Config (JSON)");
  });
});
