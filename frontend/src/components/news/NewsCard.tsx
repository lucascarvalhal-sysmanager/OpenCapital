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

  return d.toLocaleDateString("pt-BR", { day: "2-digit", month: "short" });
}

/** Deduplicated source names from title_references */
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

function LikeButton({
  item,
  onToggleLike,
  className,
}: {
  item: NewsItem;
  onToggleLike: (id: string) => void;
  className?: string;
}) {
  return (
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
        className,
      )}
    >
      <Heart className={cn("size-3", item.liked && "fill-red-500")} />
      {item.like_count > 0 && <span>{item.like_count}</span>}
    </button>
  );
}

function Thumbnail({
  src,
  alt,
  className,
  sizes,
  priority,
}: {
  src: string | null;
  alt: string;
  className?: string;
  sizes?: string;
  priority?: boolean;
}) {
  if (src && src.length > 0) {
    return (
      <Image
        src={src}
        alt={alt}
        fill
        className={cn("object-cover", className)}
        sizes={sizes ?? "(max-width: 768px) 100vw, 50vw"}
        priority={priority}
      />
    );
  }
  return (
    <div className="flex h-full items-center justify-center bg-gradient-to-br from-primary/10 to-muted/10">
      <div className="text-[20px] text-muted-foreground/10">📰</div>
    </div>
  );
}

/** Compact source pills */
function SourceLine({ sources }: { sources: string[] }) {
  if (!sources.length) return null;
  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {sources.map((name) => (
        <span
          key={name}
          className="rounded bg-muted/40 px-1.5 py-0.5 text-[9px] font-medium uppercase tracking-wider text-muted-foreground/50"
        >
          {name}
        </span>
      ))}
    </div>
  );
}

interface NewsCardProps {
  item: NewsItem;
  onToggleLike: (id: string) => void;
  variant?: "featured" | "horizontal" | "vertical";
  className?: string;
  style?: React.CSSProperties;
  serifClass?: string;
}

export function NewsCard({
  item,
  onToggleLike,
  variant = "vertical",
  className,
  style,
  serifClass,
}: NewsCardProps) {
  const href = `/news/${item.macrotheme}/${item.year}/${item.month}/${item.day}/${item.slug}`;
  const themeLabel = MACROTHEME_LABELS[item.macrotheme] ?? item.macrotheme;
  const sources = getSources(item);

  // ─── Hero / Featured ───
  if (variant === "featured") {
    return (
      <Link
        href={href}
        className={cn(
          "group relative flex min-h-[280px] overflow-hidden rounded-2xl md:min-h-[360px]",
          className,
        )}
        style={style}
      >
        <div className="absolute inset-0">
          <Thumbnail
            src={item.thumbnail}
            alt={item.title}
            className="transition-transform duration-700 group-hover:scale-[1.03]"
            sizes="100vw"
            priority
          />
        </div>

        <div className="absolute inset-0 bg-gradient-to-t from-black via-black/50 to-black/5" />
        <div className="absolute inset-0 rounded-2xl border border-white/[0.06] transition-colors duration-300 group-hover:border-white/[0.12]" />

        <div className="relative flex flex-1 flex-col justify-end p-5 md:p-8">
          <div className="mb-2 flex items-center gap-2.5">
            <span className="rounded-full bg-primary px-2.5 py-0.5 text-[9px] font-bold uppercase tracking-[0.15em] text-primary-foreground">
              {themeLabel}
            </span>
            {item.theme && item.theme !== item.macrotheme && (
              <span className="text-[11px] text-white/40">{item.theme}</span>
            )}
          </div>

          <h2
            className={cn(
              "text-[20px] leading-[1.2] text-white sm:text-[24px] md:text-[30px] md:max-w-[75%]",
              serifClass,
            )}
          >
            {item.title}
          </h2>

          <div className="mt-3 flex items-center gap-3">
            {sources.length > 0 && (
              <>
                <div className="flex items-center gap-1.5">
                  {sources.map((name) => (
                    <span
                      key={name}
                      className="rounded bg-white/10 px-1.5 py-0.5 text-[9px] font-medium uppercase tracking-wider text-white/40 backdrop-blur-sm"
                    >
                      {name}
                    </span>
                  ))}
                </div>
                <span className="text-white/15">·</span>
              </>
            )}
            <time
              className="text-[11px] text-white/35"
              dateTime={item.published_at}
            >
              {formatRelativeDate(item.published_at)}
            </time>
            <LikeButton
              item={item}
              onToggleLike={onToggleLike}
              className={cn(
                item.liked
                  ? "text-red-400"
                  : "text-white/25 hover:text-red-300",
              )}
            />
          </div>
        </div>
      </Link>
    );
  }

  // ─── Horizontal Card (image left, text right) ───
  if (variant === "horizontal") {
    return (
      <Link
        href={href}
        className={cn(
          "group flex flex-col overflow-hidden rounded-lg border border-border/15 bg-card/20 transition-all duration-300 hover:border-primary/15 hover:bg-card/50 md:flex-row",
          className,
        )}
        style={style}
      >
        <div className="relative aspect-[16/9] w-full shrink-0 overflow-hidden md:aspect-auto md:w-[40%]">
          <Thumbnail
            src={item.thumbnail}
            alt={item.title}
            className="transition-transform duration-500 group-hover:scale-[1.03]"
          />
        </div>

        <div className="flex flex-1 flex-col justify-between gap-2 p-3 md:p-4">
          <div className="space-y-1.5">
            <span className="text-[9px] font-bold uppercase tracking-[0.12em] text-primary/70">
              {themeLabel}
            </span>

            <h3
              className={cn(
                "line-clamp-2 text-[14px] leading-[1.3] text-foreground/90 transition-colors group-hover:text-foreground md:text-[15px]",
                serifClass,
              )}
            >
              {item.title}
            </h3>

            {item.theme && item.theme !== item.macrotheme && (
              <p className="line-clamp-1 text-[10px] text-muted-foreground/35">
                {item.theme}
              </p>
            )}

            <SourceLine sources={sources} />
          </div>

          <div className="flex items-center justify-between text-muted-foreground/35">
            <time className="text-[10px]" dateTime={item.published_at}>
              {formatRelativeDate(item.published_at)}
            </time>
            <LikeButton item={item} onToggleLike={onToggleLike} />
          </div>
        </div>
      </Link>
    );
  }

  // ─── Vertical Card (image top, text below) ───
  return (
    <Link
      href={href}
      className={cn(
        "group flex flex-col overflow-hidden rounded-lg border border-border/15 bg-card/20 transition-all duration-300 hover:border-primary/15 hover:bg-card/50",
        className,
      )}
      style={style}
    >
      <div className="relative aspect-[2/1] w-full overflow-hidden">
        <Thumbnail
          src={item.thumbnail}
          alt={item.title}
          className="transition-transform duration-500 group-hover:scale-[1.03]"
        />
      </div>

      <div className="flex flex-1 flex-col gap-1.5 p-3">
        <div className="flex items-center gap-2">
          <span className="text-[9px] font-bold uppercase tracking-[0.12em] text-primary/70">
            {themeLabel}
          </span>
          {item.theme && item.theme !== item.macrotheme && (
            <>
              <span className="text-muted-foreground/15">/</span>
              <span className="truncate text-[9px] text-muted-foreground/40">
                {item.theme}
              </span>
            </>
          )}
        </div>

        <h3
          className={cn(
            "line-clamp-2 text-[14px] leading-[1.3] text-foreground/90 transition-colors group-hover:text-foreground",
            serifClass,
          )}
        >
          {item.title}
        </h3>

        <SourceLine sources={sources} />

        <div className="mt-auto flex items-center justify-between pt-2 text-muted-foreground/35">
          <time className="text-[10px]" dateTime={item.published_at}>
            {formatRelativeDate(item.published_at)}
          </time>
          <LikeButton item={item} onToggleLike={onToggleLike} />
        </div>
      </div>
    </Link>
  );
}
