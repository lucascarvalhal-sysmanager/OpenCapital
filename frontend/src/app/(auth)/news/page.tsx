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

const MACROTHEMES = [
  { value: "equities", label: "Ações" },
  { value: "crypto", label: "Crypto" },
  { value: "macro", label: "Macro" },
  { value: "economy", label: "Economia" },
  { value: "fixed-income", label: "Renda Fixa" },
  { value: "forex", label: "Forex" },
];

function FeedSkeleton() {
  return (
    <div className="space-y-10">
      {/* Hero skeleton */}
      <Skeleton className="aspect-[21/9] w-full rounded-2xl" />

      {/* Grid skeleton */}
      <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 6 }).map((_, i) => (
          <div
            key={i}
            className="overflow-hidden rounded-xl border border-border/20"
          >
            <Skeleton className="aspect-[16/9] w-full rounded-none" />
            <div className="space-y-3 p-4">
              <Skeleton className="h-3 w-16" />
              <Skeleton className="h-5 w-full" />
              <Skeleton className="h-5 w-2/3" />
              <div className="flex justify-between pt-3">
                <Skeleton className="h-3 w-16" />
                <Skeleton className="h-3 w-8" />
              </div>
            </div>
          </div>
        ))}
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
    macrotheme,
    setMacrotheme,
    loadMore,
    toggleLike,
    reload,
  } = useFeed();

  const heroItem = items[0];
  const gridItems = items.slice(1);

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:py-12">
      {/* ─── Editorial Header ─── */}
      <div className="mb-8 animate-capital-reveal">
        {/* Decorative accent line */}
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

          {/* Date — editorial style */}
          <time className="hidden text-right text-[11px] uppercase tracking-[0.15em] text-muted-foreground/30 sm:block">
            {new Date().toLocaleDateString("pt-BR", {
              weekday: "long",
              day: "2-digit",
              month: "long",
              year: "numeric",
            })}
          </time>
        </div>

        {/* Divider */}
        <div className="mt-5 h-px bg-border/30" />
      </div>

      {/* ─── Macrotheme Filter ─── */}
      <div
        className="mb-8 flex flex-wrap items-center gap-1.5 animate-capital-reveal"
        style={{ animationDelay: "80ms" }}
      >
        <button
          type="button"
          onClick={() => setMacrotheme(null)}
          className={cn(
            "rounded-full px-3.5 py-1.5 text-[11px] font-medium tracking-wide transition-all duration-200",
            macrotheme === null
              ? "bg-foreground text-background"
              : "text-muted-foreground/50 hover:text-foreground",
          )}
        >
          Todas
        </button>
        {MACROTHEMES.map((mt) => (
          <button
            key={mt.value}
            type="button"
            onClick={() =>
              setMacrotheme(mt.value === macrotheme ? null : mt.value)
            }
            className={cn(
              "rounded-full px-3.5 py-1.5 text-[11px] font-medium tracking-wide transition-all duration-200",
              macrotheme === mt.value
                ? "bg-foreground text-background"
                : "text-muted-foreground/50 hover:text-foreground",
            )}
          >
            {mt.label}
          </button>
        ))}
      </div>

      {/* ─── Loading ─── */}
      {isLoading && <FeedSkeleton />}

      {/* ─── Error ─── */}
      {error && !isLoading && (
        <div className="flex flex-col items-center gap-4 py-20 text-center animate-fade-in">
          <div className="h-px w-12 bg-loss/40" />
          <p className="text-[14px] text-muted-foreground/60">{error}</p>
          <Button variant="outline" size="sm" onClick={reload} className="mt-2">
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
              style={{ animationDelay: "120ms" }}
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
              style={{ animationDelay: "200ms" }}
            >
              <span className="text-[10px] font-bold uppercase tracking-[0.2em] text-muted-foreground/30">
                Mais noticias
              </span>
              <div className="h-px flex-1 bg-border/20" />
            </div>
          )}

          {/* Grid */}
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3 stagger-children">
            {gridItems.map((item) => (
              <NewsCard
                key={item.id}
                item={item}
                onToggleLike={toggleLike}
                serifClass={spectral.className}
              />
            ))}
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
