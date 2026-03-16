"use client";

import { useEffect, useState } from "react";
import { Spectral } from "next/font/google";
import Image from "next/image";
import Link from "next/link";
import { ArrowRight, Newspaper } from "lucide-react";

import { Skeleton } from "@/components/ui/skeleton";
import { apiRequest } from "@/lib/api-client";
import { cn } from "@/lib/utils";
import type { NewsItem } from "@/hooks/use-feed";

const spectral = Spectral({
  subsets: ["latin"],
  display: "swap",
  weight: ["400", "500"],
});

const MACROTHEME_LABELS: Record<string, string> = {
  equities: "Ações",
  crypto: "Crypto",
  macro: "Macro",
  economy: "Economia",
  "fixed-income": "Renda Fixa",
  forex: "Forex",
};

interface NewsListPayload {
  items: NewsItem[];
  cursor_next: string | null;
}

interface RecommendedPayload {
  articles: NewsItem[];
  correlated: boolean;
}

function getSources(item: NewsItem): string[] {
  if (!item.title_references?.length) return [];
  const seen = new Set<string>();
  const names: string[] = [];
  for (const ref of item.title_references) {
    if (ref.source_name && !seen.has(ref.source_name)) {
      seen.add(ref.source_name);
      names.push(ref.source_name);
    }
  }
  return names;
}

function articleHref(item: NewsItem): string {
  return `/news/${item.macrotheme}/${item.year}/${item.month}/${item.day}/${item.slug}`;
}

function FeedSkeleton() {
  return (
    <div className="space-y-3">
      {/* Hero skeleton — image left, text right */}
      <div className="flex flex-col overflow-hidden rounded-lg border border-border/10 sm:flex-row">
        <Skeleton className="aspect-[16/9] w-full sm:aspect-auto sm:min-h-[180px] sm:w-[45%]" />
        <div className="flex-1 space-y-2.5 p-4">
          <Skeleton className="h-2.5 w-14" />
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-3/4" />
          <Skeleton className="h-3 w-full" />
          <Skeleton className="h-3 w-2/3" />
          <Skeleton className="mt-2 h-3 w-24" />
        </div>
      </div>

      {/* 3 compact skeletons side by side */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
        {[0, 1, 2].map((i) => (
          <div key={i} className="flex gap-2.5 rounded-lg border border-border/10 p-2">
            <Skeleton className="size-14 shrink-0 rounded-md sm:size-16" />
            <div className="flex-1 space-y-1.5 py-1">
              <Skeleton className="h-2 w-10" />
              <Skeleton className="h-3 w-full" />
              <Skeleton className="h-3 w-3/4" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function getSourcesWithLogo(item: NewsItem): { name: string; logo: string | null }[] {
  if (!item.title_references?.length) return [];
  const seen = new Set<string>();
  const result: { name: string; logo: string | null }[] = [];
  for (const ref of item.title_references) {
    if (ref.source_name && !seen.has(ref.source_name)) {
      seen.add(ref.source_name);
      result.push({ name: ref.source_name, logo: ref.source_logo });
    }
  }
  return result;
}

function HeroRow({ item, excerpt }: { item: NewsItem; excerpt?: string }) {
  const sources = getSourcesWithLogo(item);

  return (
    <Link
      href={articleHref(item)}
      className="group flex flex-col overflow-hidden rounded-lg border border-border/10 bg-card/10 transition-all duration-300 hover:border-primary/12 hover:bg-card/25 sm:flex-row"
    >
      {/* Image — takes one column */}
      <div className="relative aspect-[16/9] w-full shrink-0 overflow-hidden sm:aspect-auto sm:min-h-[180px] sm:w-[45%]">
        {item.thumbnail && item.thumbnail.length > 0 ? (
          <Image
            src={item.thumbnail}
            alt={item.title}
            fill
            className="object-cover transition-transform duration-500 group-hover:scale-[1.03]"
            sizes="(max-width: 640px) 100vw, 280px"
          />
        ) : (
          <div className="flex h-full min-h-[160px] items-center justify-center bg-gradient-to-br from-primary/8 to-muted/5">
            <Newspaper className="size-6 text-muted-foreground/8" />
          </div>
        )}
      </div>

      {/* Text — aligned to top */}
      <div className="flex min-w-0 flex-1 flex-col gap-1.5 p-3 sm:p-4">
        <span className="text-[8px] font-bold uppercase tracking-[0.12em] text-primary/55">
          {MACROTHEME_LABELS[item.macrotheme] ?? item.macrotheme}
        </span>

        <h4
          className={cn(
            "line-clamp-2 text-[15px] leading-[1.3] text-foreground/80 transition-colors group-hover:text-foreground",
            spectral.className,
          )}
        >
          {item.title}
        </h4>

        {excerpt && (
          <p className="line-clamp-3 text-[12px] leading-[1.5] text-muted-foreground/40">
            {excerpt}
          </p>
        )}

        {sources.length > 0 && (
          <div className="mt-auto flex flex-wrap items-center gap-1.5 pt-1">
            {sources.slice(0, 3).map((s) => (
              <span
                key={s.name}
                className="flex items-center gap-1 rounded bg-muted/25 px-1.5 py-[2px] text-[7px] font-medium uppercase tracking-wider text-muted-foreground/30"
              >
                {s.logo && (
                  /* eslint-disable-next-line @next/next/no-img-element */
                  <img
                    src={s.logo}
                    alt={s.name}
                    className="size-3 rounded-sm object-contain"
                  />
                )}
                {s.name}
              </span>
            ))}
          </div>
        )}
      </div>
    </Link>
  );
}

function CompactRow({ item }: { item: NewsItem }) {
  const sources = getSources(item);

  return (
    <Link
      href={articleHref(item)}
      className="group flex gap-2.5 overflow-hidden rounded-lg border border-border/10 bg-card/10 p-2 transition-all duration-300 hover:border-primary/12 hover:bg-card/25"
    >
      {/* Thumbnail */}
      <div className="relative size-14 shrink-0 overflow-hidden rounded-md sm:size-16">
        {item.thumbnail && item.thumbnail.length > 0 ? (
          <Image
            src={item.thumbnail}
            alt={item.title}
            fill
            className="object-cover transition-transform duration-500 group-hover:scale-[1.05]"
            sizes="64px"
          />
        ) : (
          <div className="flex h-full items-center justify-center bg-gradient-to-br from-primary/8 to-muted/5">
            <Newspaper className="size-3.5 text-muted-foreground/8" />
          </div>
        )}
      </div>

      {/* Content */}
      <div className="flex min-w-0 flex-1 flex-col justify-center gap-0.5">
        <span className="text-[7px] font-bold uppercase tracking-[0.12em] text-primary/55">
          {MACROTHEME_LABELS[item.macrotheme] ?? item.macrotheme}
        </span>

        <h4
          className={cn(
            "line-clamp-2 text-[12px] leading-[1.3] text-foreground/75 transition-colors group-hover:text-foreground",
            spectral.className,
          )}
        >
          {item.title}
        </h4>

        {sources.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {sources.slice(0, 1).map((name) => (
              <span
                key={name}
                className="rounded bg-muted/20 px-1 py-[1px] text-[7px] font-medium uppercase tracking-wider text-muted-foreground/25"
              >
                {name}
              </span>
            ))}
          </div>
        )}
      </div>
    </Link>
  );
}

interface ArticleDetail {
  paragraphs?: { text: string }[];
}

export function KlarifeedSection() {
  const [items, setItems] = useState<NewsItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [heroExcerpt, setHeroExcerpt] = useState<string | undefined>();
  const [isCorrelated, setIsCorrelated] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        let articles: NewsItem[] = [];
        let correlated = false;

        try {
          const rec = await apiRequest<RecommendedPayload>(
            "/api/v1/news/recommended",
          );
          articles = rec.articles ?? [];
          correlated = rec.correlated ?? false;
        } catch {
          // Fallback to plain listing
          const data = await apiRequest<NewsListPayload>(
            "/api/v1/news?limit=4",
          );
          articles = data.items ?? [];
        }

        if (cancelled) return;
        setItems(articles);
        setIsCorrelated(correlated);

        // Fetch first paragraph of hero article
        const hero = articles[0];
        if (hero) {
          try {
            const detail = await apiRequest<ArticleDetail>(
              `/api/v1/news/${hero.macrotheme}/${hero.year}/${hero.month}/${hero.day}/${hero.slug}`,
            );
            if (cancelled) return;
            const firstParagraph = detail.paragraphs?.[0]?.text;
            if (firstParagraph) setHeroExcerpt(firstParagraph);
          } catch {
            // Excerpt is optional — ignore errors
          }
        }
      } catch {
        // Silently fail — dashboard still works without news
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  if (!isLoading && items.length === 0) {
    return null;
  }

  return (
    <section className="space-y-3">
      {/* Section header */}
      <div className="flex items-center gap-3">
        <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
          <Newspaper className="size-3.5 text-primary" />
        </div>
        <h2 className="text-data font-semibold uppercase tracking-wider text-foreground/80">
          Klarifeed
        </h2>
        {isCorrelated && (
          <span className="rounded-md bg-primary/8 px-2 py-0.5 text-[8px] font-bold uppercase tracking-wider text-primary/60">
            Baseado na sua carteira
          </span>
        )}
        <div className="h-px flex-1 bg-gradient-to-r from-border/60 to-transparent" />
        <Link
          href="/news"
          className="flex items-center gap-1 text-[11px] font-medium text-primary/70 transition-colors hover:text-primary"
        >
          Ver todas
          <ArrowRight className="size-3" />
        </Link>
      </div>

      {isLoading ? (
        <FeedSkeleton />
      ) : (
        <div className="space-y-3">
          {/* Hero — image left, text right */}
          {items[0] && <HeroRow item={items[0]} excerpt={heroExcerpt} />}

          {/* 3 compact cards side by side */}
          {items.length > 1 && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              {items.slice(1, 4).map((item) => (
                <CompactRow key={item.id} item={item} />
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
