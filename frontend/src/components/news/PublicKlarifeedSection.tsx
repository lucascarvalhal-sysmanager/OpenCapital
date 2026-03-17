"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";

const MACROTHEME_LABELS: Record<string, string> = {
  equities: "Acoes",
  crypto: "Crypto",
  macro: "Macro",
  economy: "Economia",
  "fixed-income": "Renda Fixa",
  forex: "Forex",
};

interface PublicNewsItem {
  id: string;
  title: string;
  slug: string;
  macrotheme: string;
  theme: string;
  thumbnail: string | null;
  published_at: string;
  year: number;
  month: number;
  day: number;
  title_references?: { source_name: string }[];
}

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

function getSources(item: PublicNewsItem): string[] {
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

function buildHref(item: PublicNewsItem): string {
  return `/artigo/${item.macrotheme}/${item.year}/${item.month}/${item.day}/${item.slug}`;
}

function FeaturedCard({ item }: { item: PublicNewsItem }) {
  const themeLabel = MACROTHEME_LABELS[item.macrotheme] ?? item.macrotheme;
  const sources = getSources(item);

  return (
    <Link
      href={buildHref(item)}
      className="group relative flex min-h-[260px] overflow-hidden rounded-xl sm:min-h-[320px]"
    >
      <div className="absolute inset-0">
        {item.thumbnail ? (
          <Image
            src={item.thumbnail}
            alt={item.title}
            fill
            className="object-cover transition-transform duration-700 group-hover:scale-[1.03]"
            sizes="(max-width: 768px) 100vw, 60vw"
          />
        ) : (
          <div className="flex h-full items-center justify-center bg-gradient-to-br from-primary/8 to-muted/5" />
        )}
      </div>
      <div className="absolute inset-0 bg-gradient-to-t from-black via-black/50 to-black/5" />
      <div className="absolute inset-0 rounded-xl border border-white/[0.06] transition-colors duration-300 group-hover:border-white/[0.12]" />

      <div className="relative flex flex-1 flex-col justify-end p-5 sm:p-8">
        <div className="mb-2 flex items-center gap-2.5">
          <span className="inline-block size-[5px] rounded-full bg-primary" />
          <span className="text-[9px] font-bold uppercase tracking-[0.15em] text-primary-foreground/80">
            {themeLabel}
          </span>
        </div>
        <h3 className="text-[18px] leading-[1.2] text-white sm:text-[22px] sm:max-w-[85%]">
          {item.title}
        </h3>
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
              <span className="text-white/15">&middot;</span>
            </>
          )}
          <time
            className="font-mono text-[10px] text-white/30"
            dateTime={item.published_at}
          >
            {formatRelativeDate(item.published_at)}
          </time>
        </div>
      </div>
    </Link>
  );
}

function CompactCard({ item }: { item: PublicNewsItem }) {
  const themeLabel = MACROTHEME_LABELS[item.macrotheme] ?? item.macrotheme;
  const sources = getSources(item);

  return (
    <Link
      href={buildHref(item)}
      className="group flex gap-3 overflow-hidden rounded-xl border border-border/8 p-2.5 transition-all duration-300 hover:border-primary/10 hover:bg-card/20"
    >
      <div className="relative size-[72px] shrink-0 overflow-hidden rounded-lg sm:size-[80px]">
        {item.thumbnail ? (
          <Image
            src={item.thumbnail}
            alt={item.title}
            fill
            className="object-cover transition-transform duration-500 group-hover:scale-[1.05]"
            sizes="80px"
          />
        ) : (
          <div className="flex h-full items-center justify-center bg-gradient-to-br from-primary/8 to-muted/5" />
        )}
      </div>
      <div className="flex min-w-0 flex-1 flex-col justify-between py-0.5">
        <div>
          <div className="mb-1 flex items-center gap-1.5">
            <span className="inline-block size-[4px] rounded-full bg-primary/50" />
            <span className="text-[9px] font-bold uppercase tracking-[0.12em] text-primary/55">
              {themeLabel}
            </span>
          </div>
          <h3 className="line-clamp-2 text-[13px] leading-[1.3] text-foreground/75 transition-colors duration-300 group-hover:text-foreground/95">
            {item.title}
          </h3>
        </div>
        <div className="flex items-center gap-1.5">
          {sources.length > 0 && (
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
          )}
          {sources.length > 0 && <span className="text-border/12">&middot;</span>}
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

async function fetchPublicNews(): Promise<PublicNewsItem[]> {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL;
  if (!apiUrl) return [];

  try {
    const res = await fetch(`${apiUrl}/api/v1/news?limit=5`);
    if (!res.ok) return [];
    const json = await res.json();
    return json.data?.items ?? [];
  } catch {
    return [];
  }
}

export function PublicKlarifeedSection() {
  const [items, setItems] = useState<PublicNewsItem[]>([]);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetchPublicNews().then((news) => {
      if (!cancelled) {
        setItems(news);
        setLoaded(true);
      }
    });
    return () => {
      cancelled = true;
    };
  }, []);

  // Not loaded yet or no items — hide section
  if (!loaded || items.length === 0) return null;

  const [featured, ...rest] = items;

  return (
    <div className="mt-12 grid gap-4 lg:grid-cols-[1fr_1fr]">
      {/* Featured card — first item */}
      <FeaturedCard item={featured} />

      {/* Compact cards — remaining items */}
      <div className="flex flex-col gap-3">
        {rest.map((item) => (
          <CompactCard key={item.id} item={item} />
        ))}
      </div>
    </div>
  );
}
