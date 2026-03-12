"use client";

import { Spectral } from "next/font/google";
import { Loader2, RefreshCw } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { NewsCard } from "@/components/news/NewsCard";
import { useFeed } from "@/hooks/use-feed";
import { cn } from "@/lib/utils";

const spectral = Spectral({
  subsets: ["latin"],
  display: "swap",
  weight: ["400", "500", "600"],
});

function FeedSkeleton() {
  return (
    <div className="space-y-10">
      {/* Hero skeleton */}
      <Skeleton className="aspect-[21/9] w-full rounded-2xl" />

      {/* Editorial grid skeleton — alternating rows */}
      <div className="space-y-6">
        {/* Row: horizontal + vertical */}
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          <div className="overflow-hidden rounded-xl border border-border/20">
            <div className="flex flex-col md:flex-row">
              <Skeleton className="aspect-[16/9] w-full md:aspect-auto md:h-[220px] md:w-[45%]" />
              <div className="flex-1 space-y-3 p-4">
                <Skeleton className="h-3 w-16" />
                <Skeleton className="h-5 w-full" />
                <Skeleton className="h-5 w-2/3" />
                <Skeleton className="mt-4 h-3 w-20" />
              </div>
            </div>
          </div>
          <div className="overflow-hidden rounded-xl border border-border/20">
            <Skeleton className="aspect-[16/9] w-full" />
            <div className="space-y-3 p-4">
              <Skeleton className="h-3 w-16" />
              <Skeleton className="h-5 w-full" />
              <Skeleton className="h-5 w-2/3" />
              <Skeleton className="mt-4 h-3 w-20" />
            </div>
          </div>
        </div>

        {/* Row: vertical + horizontal */}
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          <div className="overflow-hidden rounded-xl border border-border/20">
            <Skeleton className="aspect-[16/9] w-full" />
            <div className="space-y-3 p-4">
              <Skeleton className="h-3 w-16" />
              <Skeleton className="h-5 w-full" />
              <Skeleton className="h-5 w-2/3" />
              <Skeleton className="mt-4 h-3 w-20" />
            </div>
          </div>
          <div className="overflow-hidden rounded-xl border border-border/20">
            <div className="flex flex-col md:flex-row">
              <Skeleton className="aspect-[16/9] w-full md:aspect-auto md:h-[220px] md:w-[45%]" />
              <div className="flex-1 space-y-3 p-4">
                <Skeleton className="h-3 w-16" />
                <Skeleton className="h-5 w-full" />
                <Skeleton className="h-5 w-2/3" />
                <Skeleton className="mt-4 h-3 w-20" />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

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

  const heroItem = items[0];
  const gridItems = items.slice(1);

  // Group items into pairs for the alternating layout
  const pairs: [typeof gridItems[0], (typeof gridItems)[0] | undefined][] = [];
  for (let i = 0; i < gridItems.length; i += 2) {
    pairs.push([gridItems[i], gridItems[i + 1]]);
  }

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:py-12">
      {/* ─── Editorial Header ─── */}
      <div className="mb-10 animate-capital-reveal">
        <div className="mb-6 h-px w-16 bg-primary/60" />

        <div className="flex items-end justify-between">
          <div>
            <h1
              className={cn(
                "text-[32px] tracking-tight text-foreground md:text-[42px]",
                spectral.className,
              )}
            >
              Klarifeed
            </h1>
            <p className="mt-1.5 text-[13px] text-muted-foreground/50">
              Curadoria editorial de noticias financeiras
            </p>
          </div>

          <time className="hidden text-right text-[11px] uppercase tracking-[0.15em] text-muted-foreground/30 sm:block">
            {new Date().toLocaleDateString("pt-BR", {
              weekday: "long",
              day: "2-digit",
              month: "long",
              year: "numeric",
            })}
          </time>
        </div>

        <div className="mt-5 h-px bg-border/30" />
      </div>

      {/* ─── Loading ─── */}
      {isLoading && <FeedSkeleton />}

      {/* ─── Error ─── */}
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

      {/* ─── Empty ─── */}
      {!isLoading && !error && items.length === 0 && (
        <div className="flex flex-col items-center gap-4 py-20 text-center animate-fade-in">
          <div className="h-px w-12 bg-border/30" />
          <p
            className={cn(
              "text-[20px] text-muted-foreground/30",
              spectral.className,
            )}
          >
            Nenhuma noticia no momento
          </p>
          <p className="text-[12px] text-muted-foreground/20">
            Volte mais tarde para conferir as ultimas noticias
          </p>
        </div>
      )}

      {/* ─── Content ─── */}
      {!isLoading && !error && items.length > 0 && (
        <>
          {/* Hero article */}
          {heroItem && (
            <div
              className="mb-10 animate-capital-reveal"
              style={{ animationDelay: "100ms" }}
            >
              <NewsCard
                item={heroItem}
                onToggleLike={toggleLike}
                variant="featured"
                serifClass={spectral.className}
              />
            </div>
          )}

          {/* Section divider */}
          {gridItems.length > 0 && (
            <div
              className="mb-8 flex items-center gap-4 animate-capital-reveal"
              style={{ animationDelay: "180ms" }}
            >
              <span className="text-[10px] font-bold uppercase tracking-[0.2em] text-muted-foreground/30">
                Mais noticias
              </span>
              <div className="h-px flex-1 bg-border/20" />
            </div>
          )}

          {/* Editorial grid — alternating rows */}
          <div className="space-y-6">
            {pairs.map((pair, pairIndex) => {
              const [first, second] = pair;
              const isEven = pairIndex % 2 === 0;

              // Alternate: even rows = [horizontal, vertical]
              //            odd rows  = [vertical, horizontal]
              const firstVariant = isEven ? "horizontal" : "vertical";
              const secondVariant = isEven ? "vertical" : "horizontal";

              return (
                <div
                  key={first.id}
                  className="grid grid-cols-1 gap-6 md:grid-cols-2 animate-capital-reveal"
                  style={{
                    animationDelay: `${240 + pairIndex * 80}ms`,
                  }}
                >
                  <NewsCard
                    item={first}
                    onToggleLike={toggleLike}
                    variant={firstVariant}
                    serifClass={spectral.className}
                  />
                  {second && (
                    <NewsCard
                      item={second}
                      onToggleLike={toggleLike}
                      variant={secondVariant}
                      serifClass={spectral.className}
                    />
                  )}
                </div>
              );
            })}
          </div>

          {/* Load more */}
          {cursorNext && (
            <div className="mt-12 flex justify-center animate-fade-in">
              <Button
                variant="outline"
                onClick={loadMore}
                disabled={isLoadingMore}
                className="min-w-[200px] rounded-full border-border/20 text-[12px] tracking-wide text-muted-foreground/60 hover:border-border/40 hover:text-foreground"
              >
                {isLoadingMore ? (
                  <>
                    <Loader2 className="mr-2 size-3.5 animate-spin" />
                    Carregando...
                  </>
                ) : (
                  "Carregar mais"
                )}
              </Button>
            </div>
          )}
        </>
      )}
    </main>
  );
}
