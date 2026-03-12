"use client";

import { Loader2, Newspaper, RefreshCw } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { NewsCard } from "@/components/news/NewsCard";
import { useFeed } from "@/hooks/use-feed";
import { cn } from "@/lib/utils";

const MACROTHEMES = [
  { value: "equities", label: "Ações" },
  { value: "crypto", label: "Crypto" },
  { value: "macro", label: "Macro" },
  { value: "fixed-income", label: "Renda Fixa" },
  { value: "forex", label: "Forex" },
];

function FeedSkeleton() {
  return (
    <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
      {Array.from({ length: 6 }).map((_, i) => (
        <div key={i} className="overflow-hidden rounded-xl border border-border/40 bg-card">
          <Skeleton className="aspect-[16/9] w-full rounded-none" />
          <div className="space-y-3 p-4">
            <Skeleton className="h-4 w-20" />
            <Skeleton className="h-5 w-full" />
            <Skeleton className="h-5 w-3/4" />
            <div className="flex justify-between pt-2">
              <Skeleton className="h-3 w-24" />
              <Skeleton className="h-3 w-10" />
            </div>
          </div>
        </div>
      ))}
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

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center gap-3">
          <Newspaper className="size-6 text-primary" />
          <h1 className="text-h2 font-semibold text-foreground">Klarifeed</h1>
        </div>
        <p className="mt-1 text-[13px] text-muted-foreground/70">
          Noticias financeiras geradas por IA com fontes verificadas
        </p>
      </div>

      {/* Macrotheme filter chips */}
      <div className="mb-6 flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => setMacrotheme(null)}
        >
          <Badge
            variant={macrotheme === null ? "default" : "outline"}
            className="cursor-pointer text-[11px]"
          >
            Todas
          </Badge>
        </button>
        {MACROTHEMES.map((mt) => (
          <button
            key={mt.value}
            type="button"
            onClick={() => setMacrotheme(mt.value === macrotheme ? null : mt.value)}
          >
            <Badge
              variant={macrotheme === mt.value ? "default" : "outline"}
              className="cursor-pointer text-[11px]"
            >
              {mt.label}
            </Badge>
          </button>
        ))}
      </div>

      {/* Loading state */}
      {isLoading && <FeedSkeleton />}

      {/* Error state */}
      {error && !isLoading && (
        <div className="flex flex-col items-center gap-4 py-16 text-center">
          <p className="text-[14px] text-muted-foreground">{error}</p>
          <Button variant="outline" size="sm" onClick={reload}>
            <RefreshCw className="mr-2 size-3.5" />
            Tentar novamente
          </Button>
        </div>
      )}

      {/* Empty state */}
      {!isLoading && !error && items.length === 0 && (
        <div className="flex flex-col items-center gap-3 py-16 text-center">
          <Newspaper className="size-12 text-muted-foreground/30" />
          <p className="text-[14px] text-muted-foreground">
            Nenhuma noticia disponivel no momento
          </p>
          <p className="text-[12px] text-muted-foreground/50">
            Volte mais tarde para conferir as ultimas noticias
          </p>
        </div>
      )}

      {/* News grid */}
      {!isLoading && !error && items.length > 0 && (
        <>
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
            {items.map((item) => (
              <NewsCard key={item.id} item={item} onToggleLike={toggleLike} />
            ))}
          </div>

          {/* Load more */}
          {cursorNext && (
            <div className="mt-8 flex justify-center">
              <Button
                variant="outline"
                onClick={loadMore}
                disabled={isLoadingMore}
                className={cn("min-w-[180px]")}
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
