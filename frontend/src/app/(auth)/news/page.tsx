"use client";

import { useEffect, useRef } from "react";
import { Spectral } from "next/font/google";
import Image from "next/image";
import Link from "next/link";
import { Heart, Loader2, Newspaper, RefreshCw } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { NewsCard } from "@/components/news/NewsCard";
import { useFeed } from "@/hooks/use-feed";
import { cn } from "@/lib/utils";
import type { NewsItem } from "@/hooks/use-feed";

const spectral = Spectral({
  subsets: ["latin"],
  display: "swap",
  weight: ["400", "500", "600", "700"],
});

/* ─── Shared Helpers ─── */

const MACROTHEME_LABELS: Record<string, string> = {
  equities: "Ações",
  crypto: "Crypto",
  macro: "Macro",
  economy: "Economia",
  "fixed-income": "Renda Fixa",
  forex: "Forex",
};

function formatRelativeDate(iso: string): string {
  const d = new Date(iso);
  const now = new Date();
  const diffMs = now.getTime() - d.getTime();
  const diffMin = Math.floor(diffMs / (1000 * 60));
  const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

  if (diffMin < 5) return "Agora";
  if (diffMin < 60) return `${diffMin} min`;
  if (diffHours < 24) return `${diffHours}h`;
  if (diffDays === 1) return "Ontem";

  return d.toLocaleDateString("pt-BR", { day: "2-digit", month: "short" });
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

/* ─── Skeleton ─── */

function FeedSkeleton() {
  return (
    <div className="space-y-10">
      {/* Hero skeleton */}
      <div className="grid grid-cols-1 gap-0 overflow-hidden rounded-xl border border-border/15 md:grid-cols-[55%_45%]">
        <Skeleton className="aspect-[16/10] w-full" />
        <div className="space-y-4 p-6 md:p-8">
          <Skeleton className="h-3 w-20" />
          <Skeleton className="h-7 w-full" />
          <Skeleton className="h-7 w-4/5" />
          <Skeleton className="h-7 w-2/3" />
          <div className="pt-4">
            <Skeleton className="h-3 w-32" />
          </div>
          <div className="flex gap-2 pt-2">
            <Skeleton className="h-4 w-14 rounded" />
            <Skeleton className="h-4 w-14 rounded" />
          </div>
        </div>
      </div>

      {/* Highlights skeleton */}
      <div className="grid grid-cols-1 gap-px overflow-hidden rounded-xl border border-border/10 bg-border/8 sm:grid-cols-3">
        {[0, 1, 2].map((i) => (
          <div key={i} className="space-y-3 bg-background p-5">
            <Skeleton className="h-2.5 w-16" />
            <Skeleton className="h-5 w-full" />
            <Skeleton className="h-5 w-3/4" />
            <Skeleton className="h-2.5 w-24" />
          </div>
        ))}
      </div>

      {/* Grid skeleton */}
      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        {[0, 1, 2, 3].map((i) => (
          <div
            key={i}
            className="overflow-hidden rounded-xl border border-border/15"
          >
            <Skeleton className="aspect-[2/1] w-full" />
            <div className="space-y-3 p-4">
              <Skeleton className="h-3 w-16" />
              <Skeleton className="h-5 w-full" />
              <Skeleton className="h-5 w-2/3" />
              <Skeleton className="h-3 w-20" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ─── Page ─── */

export default function NewsPage() {
  const {
    items,
    cursorNext,
    isLoading,
    isLoadingMore,
    error,
    loadMore,
    toggleLike,
    reload,
  } = useFeed();

  const sentinelRef = useRef<HTMLDivElement>(null);

  // Re-attach observer whenever items change (sentinel moves down in DOM)
  useEffect(() => {
    const el = sentinelRef.current;
    if (!el) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) loadMore();
      },
      { rootMargin: "200px" },
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, [items.length, loadMore]);

  // Layout distribution: hero(1) + highlights(3) + grid(rest)
  const heroItem = items[0] ?? null;
  const hasHighlights = items.length >= 5;
  const highlightItems = hasHighlights ? items.slice(1, 4) : [];
  const gridItems = hasHighlights ? items.slice(4) : items.slice(1);

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:py-12">
      {/* ═══ MASTHEAD ═══ */}
      <header className="mb-10 animate-capital-reveal">
        <div className="mb-5 flex items-start gap-4">
          {/* Accent bar */}
          <div className="mt-1 h-12 w-1 shrink-0 rounded-full bg-gradient-to-b from-primary via-primary/60 to-transparent" />

          <div className="flex-1">
            <h1
              className={cn(
                "text-[36px] leading-[0.95] tracking-[-0.02em] text-foreground md:text-[48px]",
                spectral.className,
              )}
            >
              Klarifeed
            </h1>
            <p className="mt-1.5 text-[11px] font-medium uppercase tracking-[0.2em] text-muted-foreground/35">
              Curadoria inteligente de notícias financeiras
            </p>
          </div>

          <time className="hidden pt-2 text-right font-mono text-[10px] uppercase tracking-wider text-muted-foreground/20 sm:block">
            {new Date().toLocaleDateString("pt-BR", {
              weekday: "long",
              day: "2-digit",
              month: "long",
              year: "numeric",
            })}
          </time>
        </div>

        {/* Editorial double rule */}
        <div className="space-y-[3px]">
          <div className="h-[2px] bg-primary/25" />
          <div className="h-px bg-border/15" />
        </div>
      </header>

      {/* Loading */}
      {isLoading && <FeedSkeleton />}

      {/* Error */}
      {error && !isLoading && (
        <div className="flex flex-col items-center gap-4 py-20 text-center animate-fade-in">
          <div className="h-px w-12 bg-loss/40" />
          <p className="text-[14px] text-muted-foreground/60">{error}</p>
          <Button
            variant="outline"
            size="sm"
            onClick={reload}
            className="mt-2"
          >
            <RefreshCw className="mr-2 size-3.5" />
            Tentar novamente
          </Button>
        </div>
      )}

      {/* Empty */}
      {!isLoading && !error && items.length === 0 && (
        <div className="flex flex-col items-center gap-4 py-20 text-center animate-fade-in">
          <Newspaper className="size-8 text-muted-foreground/15" />
          <p
            className={cn(
              "text-[20px] text-muted-foreground/30",
              spectral.className,
            )}
          >
            Nenhuma notícia no momento
          </p>
          <p className="text-[12px] text-muted-foreground/20">
            Volte mais tarde para conferir as últimas notícias
          </p>
        </div>
      )}

      {/* ═══ CONTENT ═══ */}
      {!isLoading && !error && items.length > 0 && (
        <div className="space-y-10">
          {/* ─── HERO ARTICLE ─── */}
          {heroItem && (
            <Link
              href={articleHref(heroItem)}
              className="group block animate-capital-reveal overflow-hidden rounded-xl border border-border/12 bg-card/15 transition-all duration-500 hover:border-primary/15 hover:bg-card/30"
              style={{ animationDelay: "80ms" }}
            >
              <div className="grid grid-cols-1 md:grid-cols-[50%_50%]">
                {/* Image */}
                <div className="relative aspect-[16/9] w-full overflow-hidden md:aspect-auto md:min-h-[220px]">
                  {heroItem.thumbnail && heroItem.thumbnail.length > 0 ? (
                    <Image
                      src={heroItem.thumbnail}
                      alt={heroItem.title}
                      fill
                      className="object-cover transition-transform duration-700 group-hover:scale-[1.03]"
                      sizes="(max-width: 768px) 100vw, 55vw"
                      priority
                    />
                  ) : (
                    <div className="flex h-full min-h-[180px] items-center justify-center bg-gradient-to-br from-primary/8 to-muted/5">
                      <Newspaper className="size-12 text-muted-foreground/8" />
                    </div>
                  )}
                </div>

                {/* Content */}
                <div className="relative flex flex-col justify-center p-4 md:p-6">
                  {/* Green accent border — editorial signature */}
                  <div className="absolute inset-y-6 left-0 hidden w-[2px] rounded-full bg-gradient-to-b from-primary/50 via-primary/25 to-transparent md:block" />

                  <div className="space-y-3.5 md:pl-7">
                    {/* Category with dot indicator */}
                    <div className="flex items-center gap-2.5">
                      <span className="inline-block size-[5px] rounded-full bg-primary/70" />
                      <span className="text-[10px] font-bold uppercase tracking-[0.15em] text-primary/70">
                        {MACROTHEME_LABELS[heroItem.macrotheme] ??
                          heroItem.macrotheme}
                      </span>
                      {heroItem.theme &&
                        heroItem.theme !== heroItem.macrotheme && (
                          <>
                            <span className="text-border/40">·</span>
                            <span className="text-[10px] text-muted-foreground/30">
                              {heroItem.theme}
                            </span>
                          </>
                        )}
                    </div>

                    {/* Title */}
                    <h2
                      className={cn(
                        "text-[20px] leading-[1.2] text-foreground/90 transition-colors duration-300 group-hover:text-foreground md:text-[22px] lg:text-[24px]",
                        spectral.className,
                      )}
                    >
                      {heroItem.title}
                    </h2>

                    {/* Timestamp + like */}
                    <div className="flex items-center gap-3 pt-0.5">
                      <time
                        className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground/25"
                        dateTime={heroItem.published_at}
                      >
                        {formatRelativeDate(heroItem.published_at)}
                      </time>
                      {heroItem.like_count > 0 && (
                        <>
                          <span className="text-border/20">·</span>
                          <span className="flex items-center gap-1 text-[10px] text-muted-foreground/20">
                            <Heart
                              className={cn(
                                "size-2.5",
                                heroItem.liked &&
                                  "fill-red-500/70 text-red-500/70",
                              )}
                            />
                            {heroItem.like_count}
                          </span>
                        </>
                      )}
                    </div>

                    {/* Source pills */}
                    {getSources(heroItem).length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pt-0.5">
                        {getSources(heroItem).map((name) => (
                          <span
                            key={name}
                            className="rounded bg-muted/25 px-2 py-[3px] text-[8px] font-semibold uppercase tracking-[0.1em] text-muted-foreground/35"
                          >
                            {name}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </Link>
          )}

          {/* ─── EM DESTAQUE ─── */}
          {highlightItems.length > 0 && (
            <div
              className="animate-capital-reveal"
              style={{ animationDelay: "160ms" }}
            >
              {/* Section label */}
              <div className="mb-5 flex items-center gap-3">
                <span className="text-[10px] font-bold uppercase tracking-[0.2em] text-primary/40">
                  Em destaque
                </span>
                <div className="h-px flex-1 bg-gradient-to-r from-border/15 to-transparent" />
              </div>

              {/* Cards with image on top */}
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                {highlightItems.map((item) => (
                  <NewsCard
                    key={item.id}
                    item={item}
                    onToggleLike={toggleLike}
                    variant="vertical"
                    serifClass={spectral.className}
                  />
                ))}
              </div>
            </div>
          )}

          {/* ─── ÚLTIMAS — editorial rhythm ─── */}
          {gridItems.length > 0 && (
            <div className="space-y-4">
              {/* Section label */}
              <div
                className="flex items-center gap-3 animate-capital-reveal"
                style={{ animationDelay: "240ms" }}
              >
                <span className="text-[10px] font-bold uppercase tracking-[0.2em] text-muted-foreground/20">
                  Últimas
                </span>
                <div className="h-px flex-1 bg-gradient-to-r from-border/15 to-transparent" />
              </div>

              {/* Repeating editorial blocks: 1 wide → 2 medium → 3 wire */}
              <div
                className="space-y-4 animate-capital-reveal"
                style={{ animationDelay: "300ms" }}
              >
                {(() => {
                  const rows: React.ReactNode[] = [];
                  let idx = 0;
                  let block = 0;

                  while (idx < gridItems.length) {
                    // ── Row A: full-width horizontal card ──
                    rows.push(
                      <NewsCard
                        key={gridItems[idx].id}
                        item={gridItems[idx]}
                        onToggleLike={toggleLike}
                        variant="horizontal"
                        serifClass={spectral.className}
                      />,
                    );
                    idx++;
                    if (idx >= gridItems.length) break;

                    // ── Row B: 2 vertical cards ──
                    const vertSlice = gridItems.slice(idx, idx + 2);
                    rows.push(
                      <div
                        key={`vert-${block}`}
                        className="grid grid-cols-1 gap-4 sm:grid-cols-2"
                      >
                        {vertSlice.map((item) => (
                          <NewsCard
                            key={item.id}
                            item={item}
                            onToggleLike={toggleLike}
                            variant="vertical"
                            serifClass={spectral.className}
                          />
                        ))}
                      </div>,
                    );
                    idx += vertSlice.length;
                    if (idx >= gridItems.length) break;

                    // ── Row C: up to 3 wire cards ──
                    const wireSlice = gridItems.slice(idx, idx + 3);
                    rows.push(
                      <div
                        key={`wire-${block}`}
                        className="grid grid-cols-1 gap-px overflow-hidden rounded-lg border border-border/8 bg-border/5 sm:grid-cols-3"
                      >
                        {wireSlice.map((item) => (
                          <NewsCard
                            key={item.id}
                            item={item}
                            onToggleLike={toggleLike}
                            variant="wire"
                            serifClass={spectral.className}
                            className="bg-background"
                          />
                        ))}
                      </div>,
                    );
                    idx += wireSlice.length;

                    // Thin divider between repeating blocks
                    if (idx < gridItems.length) {
                      rows.push(
                        <div
                          key={`div-${block}`}
                          className="mx-auto h-px w-16 bg-gradient-to-r from-transparent via-border/15 to-transparent"
                        />,
                      );
                    }

                    block++;
                  }

                  return rows;
                })()}
              </div>
            </div>
          )}

          {/* ═══ INFINITE SCROLL SENTINEL ═══ */}
          <div ref={sentinelRef} className="flex justify-center pt-4">
            {isLoadingMore && (
              <div className="flex items-center gap-2 animate-fade-in">
                <Loader2 className="size-4 animate-spin text-muted-foreground/30" />
                <span className="font-mono text-[11px] uppercase tracking-[0.15em] text-muted-foreground/30">
                  Carregando...
                </span>
              </div>
            )}
          </div>
        </div>
      )}
    </main>
  );
}
