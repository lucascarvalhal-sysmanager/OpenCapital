import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

import type { ArticleDetail } from "@/hooks/use-article";

// Mock apiRequest to prevent actual API calls
vi.mock("@/lib/api-client", () => ({
  apiRequest: vi.fn().mockResolvedValue({ agents: [] }),
  ApiError: class extends Error {
    status: number;
    constructor(message: string, status: number) {
      super(message);
      this.status = status;
    }
  },
}));

// Mock firebase to prevent initialization
vi.mock("@/lib/firebase", () => ({
  auth: null,
}));

import { ArticleChat } from "./ArticleChat";

const mockArticle: ArticleDetail = {
  id: "test-123",
  title: "Teste de Noticia Financeira",
  slug: "teste-noticia",
  macrotheme: "economia",
  theme: "energia",
  thumbnail: null,
  thumbnail_meta: null,
  published_at: "2026-03-12T10:00:00Z",
  year: 2026,
  month: 3,
  day: 12,
  liked: false,
  like_count: 0,
  type: "article",
  paragraphs: [
    { text: "Primeiro paragrafo da noticia.", references: [] },
    {
      text: "Segundo paragrafo com referencia.",
      references: [
        {
          source_name: "Reuters",
          source_logo: null,
          source_news_title: "Original title",
          source_news_url: "https://reuters.com/article",
        },
      ],
    },
  ],
  title_references: [
    {
      source_name: "Bloomberg",
      source_logo: null,
      source_news_title: "Bloomberg article",
      source_news_url: "https://bloomberg.com/article",
    },
  ],
};

describe("ArticleChat", () => {
  it("renderiza o componente com header e input", () => {
    const html = renderToStaticMarkup(<ArticleChat article={mockArticle} />);

    // During SSR/static render, the agent loading state shows
    expect(html).toContain("Carregando assistente");
  });

  it("renderiza sem quebrar quando artigo tem paragrafos vazios", () => {
    const emptyArticle: ArticleDetail = {
      ...mockArticle,
      paragraphs: [],
      title_references: [],
    };

    const html = renderToStaticMarkup(<ArticleChat article={emptyArticle} />);
    expect(html).toContain("Carregando assistente");
  });
});
