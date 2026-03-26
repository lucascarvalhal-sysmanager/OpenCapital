import type { MetadataRoute } from "next";

import { getAllFaqCategories } from "@/lib/faq";

const BASE_URL = process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface NewsItem {
  slug: string;
  macrotheme: string;
  year: number;
  month: number;
  day: number;
  published_at: string;
}

async function fetchAllPublishedArticles(): Promise<NewsItem[]> {
  const articles: NewsItem[] = [];
  let cursor: string | null = null;

  do {
    const params = new URLSearchParams({ limit: "50" });
    if (cursor) params.set("cursor", cursor);

    try {
      const res = await fetch(`${API_URL}/api/v1/news?${params.toString()}`, {
        next: { revalidate: 3600 },
      });
      if (!res.ok) break;
      const json = await res.json();
      const items = json.data?.items ?? json.data ?? [];
      if (!Array.isArray(items)) break;
      articles.push(...items);
      cursor = json.data?.cursor_next ?? null;
    } catch {
      break;
    }
  } while (cursor);

  return articles;
}

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const articles = await fetchAllPublishedArticles();

  const staticPages: MetadataRoute.Sitemap = [
    {
      url: BASE_URL,
      lastModified: new Date(),
      changeFrequency: "daily",
      priority: 1.0,
    },
    {
      url: `${BASE_URL}/faq`,
      lastModified: new Date(),
      changeFrequency: "monthly",
      priority: 0.5,
    },
  ];

  const faqCategories = getAllFaqCategories();
  const faqPages: MetadataRoute.Sitemap = faqCategories.map((cat) => ({
    url: `${BASE_URL}/faq/${cat.slug}`,
    lastModified: new Date(),
    changeFrequency: "monthly" as const,
    priority: 0.4,
  }));

  const articlePages: MetadataRoute.Sitemap = articles.map((a) => ({
    url: `${BASE_URL}/artigo/${a.macrotheme}/${a.year}/${a.month}/${a.day}/${a.slug}`,
    lastModified: new Date(a.published_at),
    changeFrequency: "daily" as const,
    priority: 0.7,
  }));

  return [...staticPages, ...faqPages, ...articlePages];
}
