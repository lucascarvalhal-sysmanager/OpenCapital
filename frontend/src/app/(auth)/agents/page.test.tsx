import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/link", () => ({
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

import AgentsCatalogPage from "./page";

describe("AgentsCatalogPage", () => {
  it("renderiza titulo do catalogo", () => {
    const html = renderToStaticMarkup(<AgentsCatalogPage />);

    expect(html).toContain("Agentes");
    expect(html).toContain("Escolha um agente");
  });
});
