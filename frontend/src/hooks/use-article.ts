"use client";

import { useCallback, useEffect, useState } from "react";

import { apiRequest } from "@/lib/api-client";

export interface ArticleReference {
  source_name: string;
  source_logo: string | null;
  source_news_title: string;
  source_news_url: string;
}

export interface ArticleParagraph {
  text: string;
  references: ArticleReference[];
}

export interface ArticleDetail {
  id: string;
  title: string;
  slug: string;
  macrotheme: string;
  theme: string;
  thumbnail: string | null;
  thumbnail_meta?: {
    source_name: string;
    source_news_url: string;
  } | null;
  published_at: string;
  year: number;
  month: number;
  day: number;
  liked: boolean;
  like_count: number;
  type: string;
  paragraphs: ArticleParagraph[];
  title_references: ArticleReference[];
}

interface ArticleParams {
  macrotheme: string;
  year: string;
  month: string;
  day: string;
  slug: string;
}

export function useArticle(params: ArticleParams) {
  const [article, setArticle] = useState<ArticleDetail | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notFound, setNotFound] = useState(false);

  const url = `/api/v1/news/${params.macrotheme}/${params.year}/${params.month}/${params.day}/${params.slug}`;

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setIsLoading(true);
      setError(null);
      setNotFound(false);

      try {
        const data = await apiRequest<ArticleDetail>(url);
        if (cancelled) return;
        setArticle(data);
      } catch (err) {
        if (cancelled) return;
        if (err instanceof Error && (err.message.includes("404") || err.message.includes("NOT_FOUND"))) {
          setNotFound(true);
        } else {
          setError(err instanceof Error ? err.message : "Erro ao carregar artigo");
        }
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, [url]);

  const toggleLike = useCallback(async () => {
    if (!article) return;
    try {
      const result = await apiRequest<{ liked: boolean; like_count: number }>(
        `/api/v1/news/${article.id}/like`,
        { method: "POST" },
      );
      setArticle((prev) =>
        prev ? { ...prev, liked: result.liked, like_count: result.like_count } : prev,
      );
    } catch {
      // Silently fail — user can retry
    }
  }, [article]);

  return { article, isLoading, error, notFound, toggleLike };
}
