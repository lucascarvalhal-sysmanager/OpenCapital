"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { apiRequest } from "@/lib/api-client";

export interface NewsSource {
  source_name: string;
  source_logo: string | null;
  source_news_title: string;
  source_news_url: string;
}

export interface NewsItem {
  id: string;
  title: string;
  slug: string;
  macrotheme: string;
  theme: string;
  thumbnail: string | null;
  published_at: string;
  createdAt: string;
  priority: number;
  year: number;
  month: number;
  day: number;
  liked: boolean;
  like_count: number;
  title_references?: NewsSource[];
}

interface NewsListPayload {
  items: NewsItem[];
  cursor_next: string | null;
}

interface LikePayload {
  liked: boolean;
  like_count: number;
}

export function useFeed() {
  const [items, setItems] = useState<NewsItem[]>([]);
  const [cursorNext, setCursorNext] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [macrotheme, setMacrothemeState] = useState<string | null>(null);

  // Refs to avoid stale closures in IntersectionObserver callbacks
  const cursorNextRef = useRef(cursorNext);
  cursorNextRef.current = cursorNext;
  const isLoadingMoreRef = useRef(isLoadingMore);
  isLoadingMoreRef.current = isLoadingMore;

  const buildUrl = useCallback(
    (cursor?: string | null) => {
      const params = new URLSearchParams();
      params.set("limit", "10");
      if (macrotheme) params.set("macrotheme", macrotheme);
      if (cursor) params.set("cursor", cursor);
      return `/api/v1/news?${params.toString()}`;
    },
    [macrotheme],
  );

  const loadInitial = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await apiRequest<NewsListPayload>(buildUrl());
      setItems(data.items ?? []);
      setCursorNext(data.cursor_next);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao carregar noticias");
    } finally {
      setIsLoading(false);
    }
  }, [buildUrl]);

  const loadMore = useCallback(async () => {
    const cursor = cursorNextRef.current;
    if (!cursor || isLoadingMoreRef.current) return;
    setIsLoadingMore(true);
    try {
      const data = await apiRequest<NewsListPayload>(buildUrl(cursor));
      setItems((prev) => [...prev, ...(data.items ?? [])]);
      setCursorNext(data.cursor_next);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao carregar mais noticias");
    } finally {
      setIsLoadingMore(false);
    }
  }, [buildUrl]);

  const setMacrotheme = useCallback((value: string | null) => {
    setMacrothemeState(value);
  }, []);

  const toggleLike = useCallback(async (newsId: string) => {
    try {
      const result = await apiRequest<LikePayload>(`/api/v1/news/${newsId}/like`, {
        method: "POST",
      });
      setItems((prev) =>
        prev.map((item) =>
          item.id === newsId
            ? { ...item, liked: result.liked, like_count: result.like_count }
            : item,
        ),
      );
    } catch {
      // Silently fail — user can retry
    }
  }, []);

  useEffect(() => {
    void loadInitial();
  }, [loadInitial]);

  return {
    items,
    cursorNext,
    isLoading,
    isLoadingMore,
    error,
    macrotheme,
    setMacrotheme,
    loadMore,
    toggleLike,
    reload: loadInitial,
  };
}
