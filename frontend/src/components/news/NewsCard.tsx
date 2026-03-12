"use client";

import { Heart } from "lucide-react";
import Image from "next/image";
import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { NewsItem } from "@/hooks/use-feed";

function formatDate(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

const MACROTHEME_LABELS: Record<string, string> = {
  equities: "Ações",
  crypto: "Crypto",
  macro: "Macro",
  "fixed-income": "Renda Fixa",
  forex: "Forex",
};

interface NewsCardProps {
  item: NewsItem;
  onToggleLike: (id: string) => void;
}

export function NewsCard({ item, onToggleLike }: NewsCardProps) {
  const href = `/news/${item.macrotheme}/${item.year}/${item.month}/${item.day}/${item.slug}`;
  const themeLabel = MACROTHEME_LABELS[item.macrotheme] ?? item.macrotheme;

  return (
    <Link
      href={href}
      className="group flex flex-col overflow-hidden rounded-xl border border-border/40 bg-card transition-all duration-200 hover:border-border-hover hover:shadow-md"
    >
      {/* Thumbnail */}
      <div className="relative aspect-[16/9] w-full overflow-hidden bg-muted">
        {item.thumbnail ? (
          <Image
            src={item.thumbnail}
            alt={item.title}
            fill
            className="object-cover transition-transform duration-300 group-hover:scale-105"
            sizes="(max-width: 768px) 100vw, (max-width: 1024px) 50vw, 33vw"
          />
        ) : (
          <div className="flex h-full items-center justify-center text-muted-foreground/30">
            <span className="text-4xl">📰</span>
          </div>
        )}
      </div>

      {/* Content */}
      <div className="flex flex-1 flex-col gap-2 p-4">
        {/* Meta row: badge + date */}
        <div className="flex items-center gap-2">
          <Badge variant="secondary" className="text-[10px] uppercase tracking-wider">
            {themeLabel}
          </Badge>
          {item.theme && item.theme !== item.macrotheme && (
            <span className="text-[11px] text-muted-foreground/60">{item.theme}</span>
          )}
        </div>

        {/* Title */}
        <h3 className="line-clamp-2 text-[15px] font-semibold leading-snug text-foreground transition-colors group-hover:text-primary">
          {item.title}
        </h3>

        {/* Footer: date + like */}
        <div className="mt-auto flex items-center justify-between pt-2">
          <time className="text-[11px] text-muted-foreground/60" dateTime={item.published_at}>
            {formatDate(item.published_at)}
          </time>

          <button
            type="button"
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              onToggleLike(item.id);
            }}
            className={cn(
              "flex items-center gap-1 rounded-full px-2 py-1 text-[11px] transition-colors",
              item.liked
                ? "text-red-500"
                : "text-muted-foreground/50 hover:text-red-400",
            )}
          >
            <Heart
              className={cn("size-3.5", item.liked && "fill-red-500")}
            />
            {item.like_count > 0 && <span>{item.like_count}</span>}
          </button>
        </div>
      </div>
    </Link>
  );
}
