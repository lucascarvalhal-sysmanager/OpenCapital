import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { LiveClassCard, type LiveClass } from "./LiveClassCard";

const BASE_CLASS: LiveClass = {
  id: "class-1",
  title: "Aula de Abertura",
  professor: "Ana",
  category: "price-action",
  sessionType: "ao-vivo",
  scheduledAt: "2026-03-10T12:00:00+00:00",
  durationMinutes: 60,
};

describe("LiveClassCard", () => {
  it("renderiza categoria, status, titulo, professor e data", () => {
    const html = renderToStaticMarkup(<LiveClassCard item={BASE_CLASS} />);

    expect(html).toContain("Aula de Abertura");
    expect(html).toContain("Prof. Ana");
    expect(html).toContain("price-action");
    expect(html).toContain("ao-vivo");
    expect(html).toContain("min");
  });

  it("renderiza status gravada quando informado", () => {
    const html = renderToStaticMarkup(
      <LiveClassCard item={{ ...BASE_CLASS, sessionType: "gravada" }} />
    );

    expect(html).toContain("gravada");
  });
});
