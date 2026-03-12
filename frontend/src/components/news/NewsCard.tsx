"use client";

import { Heart } from "lucide-react";
import Image from "next/image";
import Link from "next/link";

import { cn } from "@/lib/utils";
import type { NewsItem } from "@/hooks/use-feed";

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

  return d.toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "short",
  });
}

interface NewsCardProps {
  item: NewsItem;
  onToggleLike: (id: string) => void;
  variant?: "featured" | "default";
  className?: string;
  style?: React.CSSProperties;
  serifClass?: string;
}

export function NewsCard({
  item,
  onToggleLike,
  variant = "default",
  className,
  style,
  serifClass,
}: NewsCardProps) {
  const href = `/news/${item.macrotheme}/${item.year}/${item.month}/${item.day}/${item.slug}`;
  const themeLabel = MACROTHEME_LABELS[item.macrotheme] ?? item.macrotheme;

  if (variant === "featured") {
    return (
      <Link
        href={href}
        className={cn(
          "group relative flex min-h-[360px] overflow-hidden rounded-2xl md:min-h-[440px]",
          className,
        )}
        style={style}
      >
        {/* Background image */}
        <div className="absolute inset-0">
          {item.thumbnail && item.thumbnail.length > 0 ? (
            <Image
              src={item.thumbnail}
              alt={item.title}
              fill
              className="object-cover transition-transform duration-700 group-hover:scale-[1.03]"
              sizes="(max-width: 768px) 100vw, 100vw"
              priority
            />
          ) : (
            <div className="h-full w-full bg-gradient-to-br from-primary/20 via-background to-background" />
          )}
        </div>

        {/* Gradient overlay */}
        <div className="absolute inset-0 bg-gradient-to-t from-black via-black/50 to-black/10" />

        {/* Border on hover */}
        <div className="absolute inset-0 rounded-2xl border border-white/[0.06] transition-colors duration-300 group-hover:border-white/[0.12]" />

        {/* Content */}
        <div className="relative flex flex-1 flex-col justify-end p-6 md:p-10">
          {/* Category pill */}
          <div className="mb-4 flex items-center gap-3">
            <span className="rounded-full bg-primary px-3 py-1 text-[10px] font-bold uppercase tracking-[0.15em] text-primary-foreground">
              {themeLabel}
            </span>
            {item.theme && item.theme !== item.macrotheme && (
              <span className="text-[12px] font-medium text-white/50">
                {item.theme}
              </span>
            )}
          </div>

          {/* Title */}
          <h2
            className={cn(
              "text-[24px] leading-[1.2] text-white md:text-[34px] md:max-w-[80%] lg:text-[38px]",
              serifClass,
            )}
          >
            {item.title}
          </h2>

          {/* Footer */}
          <div className="mt-5 flex items-center gap-4 border-t border-white/10 pt-4">
            <time
              className="text-[12px] font-medium text-white/40"
              dateTime={item.published_at}
            >
              {formatRelativeDate(item.published_at)}
            </time>

            <span className="text-white/15">·</span>

            <button
              type="button"
              onClick={(e) => {
                e.preventDefault();
                e.stopPropagation();
                onToggleLike(item.id);
              }}
              className={cn(
                "flex items-center gap-1.5 text-[12px] transition-all duration-200",
                item.liked
                  ? "text-red-400"
                  : "text-white/30 hover:text-red-300",
              )}
            >
              <Heart
                className={cn("size-3.5", item.liked && "fill-red-400")}
              />
              {item.like_count > 0 && <span>{item.like_count}</span>}
            </button>
          </div>
        </div>
      </Link>
    );
  }

  // ─── Standard Card ───
  return (
    <Link
      href={href}
      className={cn(
        "group flex flex-col overflow-hidden rounded-xl border border-border/20 bg-card/30 transition-all duration-300 hover:border-primary/20 hover:bg-card/60 hover:shadow-lg hover:shadow-primary/[0.03]",
        className,
      )}
      style={style}
    >
      {/* Thumbnail */}
      <div className="relative aspect-[16/9] w-full overflow-hidden">
        {item.thumbnail && item.thumbnail.length > 0 ? (
          <Image
            src={item.thumbnail}
            alt={item.title}
            fill
            className="object-cover transition-transform duration-500 group-hover:scale-[1.03]"
            sizes="(max-width: 768px) 100vw, (max-width: 1024px) 50vw, 33vw"
          />
        ) : (
          <div className="flex h-full items-center justify-center bg-gradient-to-br from-muted/40 to-muted/10">
            <div className="text-[24px] text-muted-foreground/15">📰</div>
          </div>
        )}
      </div>

      {/* Content */}
      <div className="flex flex-1 flex-col p-4">
        {/* Category + Theme */}
        <div className="mb-2.5 flex items-center gap-2">
          <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-primary/80">
            {themeLabel}
          </span>
          {item.theme && item.theme !== item.macrotheme && (
            <>
              <span className="text-muted-foreground/20">/</span>
              <span className="truncate text-[10px] text-muted-foreground/50">
                {item.theme}
              </span>
            </>
          )}
        </div>

        {/* Title */}
        <h3
          className={cn(
            "line-clamp-3 text-[16px] leading-[1.35] text-foreground/90 transition-colors duration-200 group-hover:text-foreground",
            serifClass,
          )}
        >
          {item.title}
        </h3>

        {/* Footer */}
        <div className="mt-auto flex items-center justify-between border-t border-border/10 pt-3 mt-4">
          <time
            className="text-[11px] text-muted-foreground/40"
            dateTime={item.published_at}
          >
            {formatRelativeDate(item.published_at)}
          </time>
          <button
            type="button"
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              onToggleLike(item.id);
            }}
            className={cn(
              "flex items-center gap-1 text-[11px] transition-all duration-200",
              item.liked
                ? "text-red-500"
                : "text-muted-foreground/30 hover:text-red-400",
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
