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
        "flex items-center gap-1 text-[10px] transition-all duration-200",
        item.liked
          ? "text-red-500/70"
          : "text-muted-foreground/20 hover:text-red-400/60",
        className,
      )}
    >
      <Heart className={cn("size-2.5", item.liked && "fill-red-500/70")} />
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
    <div className="flex h-full items-center justify-center bg-gradient-to-br from-primary/8 to-muted/5">
      <div className="text-[18px] text-muted-foreground/8">📰</div>
    </div>
  );
}

function SourcePills({ sources }: { sources: string[] }) {
  if (!sources.length) return null;
  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {sources.map((name) => (
        <span
          key={name}
          className="rounded bg-muted/25 px-1.5 py-[2px] text-[8px] font-semibold uppercase tracking-[0.1em] text-muted-foreground/30"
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
  variant?: "featured" | "horizontal" | "vertical" | "compact" | "wire";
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
  const isRecent = formatRelativeDate(item.published_at) === "Agora";

  // ─── Hero / Featured ───
  if (variant === "featured") {
    return (
      <Link
        href={href}
        className={cn(
          "group relative flex min-h-[280px] overflow-hidden rounded-xl md:min-h-[360px]",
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
        <div className="absolute inset-0 rounded-xl border border-white/[0.06] transition-colors duration-300 group-hover:border-white/[0.12]" />

        <div className="relative flex flex-1 flex-col justify-end p-5 md:p-8">
          <div className="mb-2 flex items-center gap-2.5">
            <span className="inline-block size-[5px] rounded-full bg-primary" />
            <span className="text-[9px] font-bold uppercase tracking-[0.15em] text-primary-foreground/80">
              {themeLabel}
            </span>
          </div>

          <h2
            className={cn(
              "text-[20px] leading-[1.2] text-white sm:text-[24px] md:max-w-[75%] md:text-[30px]",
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
                      className="rounded bg-white/10 px-1.5 py-0.5 text-[8px] font-semibold uppercase tracking-[0.1em] text-white/35 backdrop-blur-sm"
                    >
                      {name}
                    </span>
                  ))}
                </div>
                <span className="text-white/15">·</span>
              </>
            )}
            <time
              className="font-mono text-[10px] text-white/30"
              dateTime={item.published_at}
            >
              {formatRelativeDate(item.published_at)}
            </time>
            <LikeButton
              item={item}
              onToggleLike={onToggleLike}
              className={cn(
                item.liked
                  ? "text-red-400/70"
                  : "text-white/20 hover:text-red-300/60",
              )}
            />
          </div>
        </div>
      </Link>
    );
  }

  // ─── Compact Card (small thumbnail left, text right) ───
  if (variant === "compact") {
    return (
      <Link
        href={href}
        className={cn(
          "group flex gap-3 overflow-hidden rounded-xl border border-border/8 p-2.5 transition-all duration-300 hover:border-primary/10 hover:bg-card/20",
          className,
        )}
        style={style}
      >
        {/* Small thumbnail */}
        <div className="relative size-[72px] shrink-0 overflow-hidden rounded-lg sm:size-[80px]">
          <Thumbnail
            src={item.thumbnail}
            alt={item.title}
            className="transition-transform duration-500 group-hover:scale-[1.05]"
            sizes="80px"
          />
        </div>

        {/* Content */}
        <div className="flex min-w-0 flex-1 flex-col justify-between py-0.5">
          <div>
            {/* Category with dot */}
            <div className="mb-1 flex items-center gap-1.5">
              <span
                className={cn(
                  "inline-block size-[4px] rounded-full",
                  isRecent ? "bg-profit animate-pulse-green" : "bg-primary/50",
                )}
              />
              <span className="text-[9px] font-bold uppercase tracking-[0.12em] text-primary/55">
                {themeLabel}
              </span>
            </div>

            {/* Title */}
            <h3
              className={cn(
                "line-clamp-2 text-[13px] leading-[1.3] text-foreground/75 transition-colors duration-300 group-hover:text-foreground/95",
                serifClass,
              )}
            >
              {item.title}
            </h3>
          </div>

          {/* Meta row */}
          <div className="flex items-center gap-1.5">
            <SourcePills sources={sources} />
            <span className="text-border/12">·</span>
            <time
              className="shrink-0 font-mono text-[10px] text-muted-foreground/20"
              dateTime={item.published_at}
            >
              {formatRelativeDate(item.published_at)}
            </time>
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
          "group flex flex-col overflow-hidden rounded-xl border border-border/10 bg-card/10 transition-all duration-400 hover:border-primary/12 hover:bg-card/25 md:flex-row",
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

        <div className="flex flex-1 flex-col justify-between gap-2 p-3.5 md:p-4">
          <div className="space-y-2">
            {/* Category with dot */}
            <div className="flex items-center gap-2">
              <span
                className={cn(
                  "inline-block size-[4px] rounded-full",
                  isRecent
                    ? "bg-profit animate-pulse-green"
                    : "bg-primary/50",
                )}
              />
              <span className="text-[9px] font-bold uppercase tracking-[0.12em] text-primary/60">
                {themeLabel}
              </span>
            </div>

            <h3
              className={cn(
                "line-clamp-2 text-[14px] leading-[1.3] text-foreground/80 transition-colors duration-300 group-hover:text-foreground md:text-[15px]",
                serifClass,
              )}
            >
              {item.title}
            </h3>

            {item.theme && item.theme !== item.macrotheme && (
              <p className="line-clamp-1 text-[10px] text-muted-foreground/25">
                {item.theme}
              </p>
            )}

            <SourcePills sources={sources} />
          </div>

          <div className="flex items-center justify-between text-muted-foreground/25">
            <time
              className="font-mono text-[10px] tracking-wider"
              dateTime={item.published_at}
            >
              {formatRelativeDate(item.published_at)}
            </time>
            <LikeButton item={item} onToggleLike={onToggleLike} />
          </div>
        </div>
      </Link>
    );
  }

  // ─── Wire Card (thumbnail left accent, financial wire style) ───
  if (variant === "wire") {
    return (
      <Link
        href={href}
        className={cn(
          "group relative flex gap-3 p-3 transition-all duration-300 hover:bg-card/15",
          className,
        )}
        style={style}
      >
        {/* Small square thumbnail */}
        <div className="relative size-[56px] shrink-0 overflow-hidden rounded-lg">
          <Thumbnail
            src={item.thumbnail}
            alt={item.title}
            className="transition-transform duration-500 group-hover:scale-[1.08]"
            sizes="56px"
          />
        </div>

        <div className="flex min-w-0 flex-1 flex-col justify-between">
          {/* Category + time inline */}
          <div className="flex items-center gap-2">
            <span
              className={cn(
                "inline-block size-[4px] rounded-full",
                isRecent ? "bg-profit animate-pulse-green" : "bg-primary/40",
              )}
            />
            <span className="text-[9px] font-bold uppercase tracking-[0.12em] text-primary/50">
              {themeLabel}
            </span>
            <span className="text-border/15">·</span>
            <time
              className="font-mono text-[9px] uppercase tracking-wider text-muted-foreground/20"
              dateTime={item.published_at}
            >
              {formatRelativeDate(item.published_at)}
            </time>
          </div>

          {/* Title */}
          <h3
            className={cn(
              "line-clamp-2 text-[13px] leading-[1.3] text-foreground/70 transition-colors duration-300 group-hover:text-foreground/95",
              serifClass,
            )}
          >
            {item.title}
          </h3>
        </div>
      </Link>
    );
  }

  // ─── Vertical Card (image top, text below) ───
  return (
    <Link
      href={href}
      className={cn(
        "group flex flex-col overflow-hidden rounded-xl border border-border/10 bg-card/10 transition-all duration-400 hover:border-primary/12 hover:bg-card/25",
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

      <div className="flex flex-1 flex-col gap-2 p-3.5">
        {/* Category with dot */}
        <div className="flex items-center gap-2">
          <span
            className={cn(
              "inline-block size-[4px] rounded-full",
              isRecent
                ? "bg-profit animate-pulse-green"
                : "bg-primary/50",
            )}
          />
          <span className="text-[9px] font-bold uppercase tracking-[0.12em] text-primary/60">
            {themeLabel}
          </span>
          {item.theme && item.theme !== item.macrotheme && (
            <>
              <span className="text-border/20">·</span>
              <span className="truncate text-[9px] text-muted-foreground/25">
                {item.theme}
              </span>
            </>
          )}
        </div>

        <h3
          className={cn(
            "line-clamp-2 text-[14px] leading-[1.3] text-foreground/80 transition-colors duration-300 group-hover:text-foreground",
            serifClass,
          )}
        >
          {item.title}
        </h3>

        <SourcePills sources={sources} />

        <div className="mt-auto flex items-center justify-between pt-1 text-muted-foreground/25">
          <time
            className="font-mono text-[10px] tracking-wider"
            dateTime={item.published_at}
          >
            {formatRelativeDate(item.published_at)}
          </time>
          <LikeButton item={item} onToggleLike={onToggleLike} />
        </div>
      </div>
    </Link>
  );
}
