import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

import AdminEducationPage from "./page";

vi.mock("@/lib/api-client", () => ({
  apiRequest: vi.fn(async (path: string) => {
    if (path.endsWith("/live")) return { classes: [] };
    if (path.endsWith("/videos")) return { videos: [] };
    return { materials: [] };
  }),
  resolveAuthToken: vi.fn(async () => "token"),
}));

describe("AdminEducationPage", () => {
  it("renderiza secoes principais", () => {
    const html = renderToStaticMarkup(<AdminEducationPage />);

    expect(html).toContain("Gestao de");
    expect(html).toContain("Educacao");
    expect(html).toContain("Aulas ao vivo");
    expect(html).toContain("Videos");
    expect(html).toContain("Biblioteca");
  });
});
