import { renderToStaticMarkup } from "react-dom/server";
import { describe, it, expect } from "vitest";

import { FaqMarkdown } from "./FaqMarkdown";

describe("FaqMarkdown", () => {
  it("renders markdown headings and paragraphs to HTML", () => {
    const md = "## Pergunta?\n\nResposta aqui.";
    const html = renderToStaticMarkup(<FaqMarkdown>{md}</FaqMarkdown>);

    expect(html).toContain("Pergunta?");
    expect(html).toContain("Resposta aqui.");
    expect(html).toContain("<h2");
    expect(html).toContain("<p");
  });

  it("renders lists correctly", () => {
    const md = "- Item A\n- Item B\n- Item C";
    const html = renderToStaticMarkup(<FaqMarkdown>{md}</FaqMarkdown>);

    expect(html).toContain("Item A");
    expect(html).toContain("Item B");
    expect(html).toContain("Item C");
    expect(html).toContain("<ul");
    expect(html).toContain("<li");
  });

  it("renders bold and links", () => {
    const md = "Texto **negrito** e [link](https://example.com).";
    const html = renderToStaticMarkup(<FaqMarkdown>{md}</FaqMarkdown>);

    expect(html).toContain("<strong");
    expect(html).toContain("negrito");
    expect(html).toContain("href=\"https://example.com\"");
    expect(html).toContain("target=\"_blank\"");
  });
});
