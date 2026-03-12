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
    <div className="space-y-4">
      {/* Hero skeleton */}
      <Skeleton className="aspect-[16/9] w-full rounded-xl" />
      <div className="space-y-2 px-1">
        <Skeleton className="h-3 w-16" />
        <Skeleton className="h-5 w-full" />
        <Skeleton className="h-5 w-2/3" />
        <Skeleton className="h-3 w-24" />
      </div>
      {/* Compact skeletons */}
      <div className="grid grid-cols-3 gap-3 pt-2">
        {[0, 1, 2].map((i) => (
          <div key={i} className="overflow-hidden rounded-xl border border-border/20">
            <Skeleton className="aspect-[3/2] w-full" />
            <div className="space-y-2 p-3">
              <Skeleton className="h-2.5 w-12" />
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-3/4" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function KlarifeedSection() {
  const [items, setItems] = useState<NewsItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const data = await apiRequest<NewsListPayload>(
          "/api/v1/news?limit=4",
        );
        if (cancelled) return;
        setItems(data.items ?? []);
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

  const featured = items[0];
  const compact = items.slice(1, 4);

  // Don't render section at all if not loading and no items
  if (!isLoading && items.length === 0) {
    return null;
  }

  return (
    <section className="space-y-4">
      {/* Section header */}
      <div className="flex items-center gap-3">
        <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
          <Newspaper className="size-3.5 text-primary" />
        </div>
        <h2 className="text-data font-semibold uppercase tracking-wider text-foreground/80">
          Klarifeed
        </h2>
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
        <div className="space-y-4">
          {/* Featured article — vertical hero, image on top */}
          {featured && (
            <Link
              href={articleHref(featured)}
              className="group block overflow-hidden rounded-xl border border-border/15 bg-card/20 transition-all duration-300 hover:border-primary/15 hover:bg-card/40"
            >
              {/* Image */}
              <div className="relative aspect-[16/9] w-full overflow-hidden">
                {featured.thumbnail ? (
                  <Image
                    src={featured.thumbnail}
                    alt={featured.title}
                    fill
                    className="object-cover transition-transform duration-500 group-hover:scale-[1.03]"
                    sizes="(max-width: 768px) 100vw, 60vw"
                  />
                ) : (
                  <div className="flex h-full min-h-[160px] items-center justify-center bg-gradient-to-br from-primary/8 to-muted/5">
                    <Newspaper className="size-8 text-muted-foreground/8" />
                  </div>
                )}
              </div>

              {/* Content */}
              <div className="space-y-2 p-4">
                <span className="text-[9px] font-bold uppercase tracking-[0.12em] text-primary/70">
                  {MACROTHEME_LABELS[featured.macrotheme] ??
                    featured.macrotheme}
                </span>

                <h3
                  className={cn(
                    "line-clamp-2 text-[17px] leading-[1.3] text-foreground/90 transition-colors group-hover:text-foreground md:text-[19px]",
                    spectral.className,
                  )}
                >
                  {featured.title}
                </h3>

                {/* Sources */}
                {getSources(featured).length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {getSources(featured).map((name) => (
                      <span
                        key={name}
                        className="rounded bg-muted/30 px-1.5 py-0.5 text-[8px] font-semibold uppercase tracking-[0.1em] text-muted-foreground/40"
                      >
                        {name}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </Link>
          )}

          {/* Compact cards — 3 columns, image on top */}
          {compact.length > 0 && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              {compact.map((item) => {
                const sources = getSources(item);
                return (
                  <Link
                    key={item.id}
                    href={articleHref(item)}
                    className="group overflow-hidden rounded-xl border border-border/12 bg-card/15 transition-all duration-300 hover:border-primary/12 hover:bg-card/30"
                  >
                    {/* Thumbnail */}
                    <div className="relative aspect-[3/2] w-full overflow-hidden">
                      {item.thumbnail && item.thumbnail.length > 0 ? (
                        <Image
                          src={item.thumbnail}
                          alt={item.title}
                          fill
                          className="object-cover transition-transform duration-500 group-hover:scale-[1.03]"
                          sizes="(max-width: 768px) 50vw, 20vw"
                        />
                      ) : (
                        <div className="flex h-full items-center justify-center bg-gradient-to-br from-primary/8 to-muted/5">
                          <Newspaper className="size-5 text-muted-foreground/8" />
                        </div>
                      )}
                    </div>

                    {/* Content */}
                    <div className="p-3">
                      <span className="text-[8px] font-bold uppercase tracking-[0.12em] text-primary/55">
                        {MACROTHEME_LABELS[item.macrotheme] ?? item.macrotheme}
                      </span>

                      <h4
                        className={cn(
                          "mt-1 line-clamp-2 text-[13px] leading-[1.3] text-foreground/75 transition-colors group-hover:text-foreground",
                          spectral.className,
                        )}
                      >
                        {item.title}
                      </h4>

                      {sources.length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-1">
                          {sources.map((name) => (
                            <span
                              key={name}
                              className="rounded bg-muted/25 px-1.5 py-0.5 text-[7px] font-medium uppercase tracking-wider text-muted-foreground/30"
                            >
                              {name}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  </Link>
                );
              })}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
