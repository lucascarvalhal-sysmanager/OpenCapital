import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

import AdminAgentsPage from "./page";

vi.mock("@/lib/api-client", () => ({
  apiRequest: vi.fn(async () => ({ agents: [] })),
  resolveAuthToken: vi.fn(async () => "token"),
}));

describe("AdminAgentsPage", () => {
  it("renderiza secoes principais", () => {
    const html = renderToStaticMarkup(<AdminAgentsPage />);

    expect(html).toContain("Registro de");
    expect(html).toContain("Agentes");
    expect(html).toContain("Novo agente");
    expect(html).toContain("Centro de Controle");
  });
});
