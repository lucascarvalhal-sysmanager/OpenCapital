import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AgentFilters } from "./AgentFilters";

describe("AgentFilters", () => {
  it("renderiza filtros de mercado e tipo", () => {
    const html = renderToStaticMarkup(
      <AgentFilters
        value={{ market: "all", type: "" }}
        onChange={() => undefined}
      />
    );

    expect(html).toContain("Filtrar por mercado");
    expect(html).toContain("Filtrar por tipo");
  });
});
