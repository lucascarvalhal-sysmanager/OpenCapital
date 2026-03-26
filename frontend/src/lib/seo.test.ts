import { describe, expect, it } from "vitest";

import { buildArticleJsonLd } from "./seo";

const article = {
  title: "Titulo do Artigo",
  published_at: "2026-03-15T10:00:00Z",
  thumbnail: "https://example.com/thumb.jpg",
  paragraphs: [
    { text: "Primeiro paragrafo do artigo com conteudo relevante." },
    { text: "Segundo paragrafo com mais detalhes." },
  ],
};
const canonicalUrl = "https://app.theopencapital.com.br/artigo/macro/2026/3/15/slug";

describe("buildArticleJsonLd", () => {
  it("gera schema NewsArticle valido", () => {
    const result = buildArticleJsonLd(article, canonicalUrl);
    expect(result["@context"]).toBe("https://schema.org");
    expect(result["@type"]).toBe("NewsArticle");
    expect(result.headline).toBe("Titulo do Artigo");
    expect(result.datePublished).toBe("2026-03-15T10:00:00Z");
    expect(result.image).toBe("https://example.com/thumb.jpg");
    expect(result.author).toEqual({ "@type": "Organization", name: "OpenCapital" });
    expect(result.publisher.name).toBe("OpenCapital");
    expect(result.mainEntityOfPage["@id"]).toBe(canonicalUrl);
  });

  it("concatena paragrafos no articleBody", () => {
    const result = buildArticleJsonLd(article, canonicalUrl);
    expect(result.articleBody).toContain("Primeiro paragrafo");
    expect(result.articleBody).toContain("Segundo paragrafo");
  });

  it("trunca articleBody a 5000 chars", () => {
    const longArticle = {
      ...article,
      paragraphs: [{ text: "x".repeat(6000) }],
    };
    const result = buildArticleJsonLd(longArticle, canonicalUrl);
    expect(result.articleBody.length).toBeLessThanOrEqual(5000);
  });

  it("usa fallback image quando thumbnail e null", () => {
    const noThumb = { ...article, thumbnail: null };
    const result = buildArticleJsonLd(noThumb, canonicalUrl);
    expect(result.image).toContain("open-capital-mark.png");
  });

  it("usa primeiro paragrafo como description truncado a 160", () => {
    const result = buildArticleJsonLd(article, canonicalUrl);
    expect(result.description.length).toBeLessThanOrEqual(160);
    expect(result.description).toContain("Primeiro paragrafo");
  });
});
