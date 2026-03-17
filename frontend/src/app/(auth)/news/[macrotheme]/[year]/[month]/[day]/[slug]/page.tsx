"use client";

import { useCallback, useState } from "react";
import { Spectral } from "next/font/google";
import Image from "next/image";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, ChevronDown, ChevronUp, ExternalLink, Heart } from "lucide-react";

import { ArticleChat } from "@/components/news/ArticleChat";
import { ShareButtons } from "@/components/news/ShareButtons";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useArticle } from "@/hooks/use-article";
import type { ArticleParagraph, ArticleReference } from "@/hooks/use-article";
import { cn } from "@/lib/utils";

const spectral = Spectral({
  subsets: ["latin"],
  display: "swap",
  weight: ["400", "500", "600"],
});

const MACROTHEME_LABELS: Record<string, string> = {
  equities: "Acoes",
  crypto: "Crypto",
  macro: "Macro",
  economy: "Economia",
  "fixed-income": "Renda Fixa",
  forex: "Forex",
};

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "long",
    year: "numeric",
  });
}

/** Short paragraphs without references are likely subheadings */
function isSubheading(p: ArticleParagraph): boolean {
  return p.text.length < 60 && p.references.length === 0;
}

function ReferenceCard({ source }: { source: ArticleReference }) {
  return (
    <a
      href={source.source_news_url}
      target="_blank"
      rel="noopener noreferrer"
      className="group/ref flex items-center gap-2.5 rounded-lg border border-border/15 bg-muted/15 px-3 py-2.5 text-[12px] transition-colors hover:border-primary/15 hover:bg-muted/30"
    >
      {source.source_logo && (
        /* eslint-disable-next-line @next/next/no-img-element */
        <img
          src={source.source_logo}
          alt=""
          className="size-4 shrink-0 rounded-sm object-contain"
        />
      )}
      <span className="shrink-0 font-medium text-muted-foreground/60">
        {source.source_name}
      </span>
      <span className="text-muted-foreground/25">&mdash;</span>
      <span className="line-clamp-1 text-foreground/60 group-hover/ref:text-foreground/80">
        {source.source_news_title}
      </span>
      <ExternalLink className="ml-auto size-3 shrink-0 text-muted-foreground/25" />
    </a>
  );
}

function ArticleSkeleton() {
  return (
    <div className="mx-auto max-w-[720px] space-y-6 px-4 py-8 sm:px-6">
      <Skeleton className="h-4 w-40" />
      <Skeleton className="h-3 w-32" />
      <Skeleton className="h-10 w-full" />
      <Skeleton className="h-10 w-3/4" />
      <Skeleton className="h-4 w-48" />
      <Skeleton className="aspect-[16/9] w-full rounded-xl" />
      <div className="space-y-4 pt-4">
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-5/6" />
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-4/5" />
      </div>
    </div>
  );
}

export default function ArticlePage() {
  const params = useParams<{
    macrotheme: string;
    year: string;
    month: string;
    day: string;
    slug: string;
  }>();

  const { article, isLoading, error, notFound, toggleLike } = useArticle({
    macrotheme: params.macrotheme,
    year: params.year,
    month: params.month,
    day: params.day,
    slug: params.slug,
  });

  const themeLabel = MACROTHEME_LABELS[params.macrotheme] ?? params.macrotheme;
  const [articleCollapsed, setArticleCollapsed] = useState(false);
  const [hasMessages, setHasMessages] = useState(false);

  const handleChatStart = useCallback(() => {
    setArticleCollapsed(true);
    setHasMessages(true);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, []);

  // ─── Loading ───
  if (isLoading) return <ArticleSkeleton />;

  // ─── 404 ───
  if (notFound) {
    return (
      <div className="mx-auto flex max-w-[720px] flex-col items-center gap-6 px-4 py-20 text-center">
        <div className="h-px w-12 bg-border/30" />
        <p
          className={cn(
            "text-[24px] text-muted-foreground/30",
            spectral.className,
          )}
        >
          Artigo nao encontrado
        </p>
        <p className="text-[13px] text-muted-foreground/40">
          Este artigo pode ter sido removido ou a URL esta incorreta.
        </p>
        <Link href="/news">
          <Button variant="outline" size="sm">
            <ArrowLeft className="mr-2 size-3.5" />
            Voltar para Klarifeed
          </Button>
        </Link>
      </div>
    );
  }

  // ─── Error ───
  if (error || !article) {
    return (
      <div className="mx-auto flex max-w-[720px] flex-col items-center gap-4 px-4 py-20 text-center">
        <div className="h-px w-12 bg-loss/40" />
        <p className="text-[14px] text-muted-foreground/60">
          {error ?? "Erro ao carregar artigo"}
        </p>
        <Link href="/news">
          <Button variant="outline" size="sm">
            <ArrowLeft className="mr-2 size-3.5" />
            Voltar para Klarifeed
          </Button>
        </Link>
      </div>
    );
  }

  // ─── Article ───
  return (
    <article className="mx-auto max-w-[720px] px-4 py-8 sm:px-6 lg:py-12">
      {/* Back link */}
      <Link
        href="/news"
        className="mb-8 inline-flex items-center gap-1.5 text-[12px] text-muted-foreground/40 transition-colors hover:text-foreground animate-fade-in"
      >
        <ArrowLeft className="size-3" />
        Klarifeed
      </Link>

      {/* ─── Collapsed article header ─── */}
      {articleCollapsed && (
        <div className="mb-6 animate-fade-in">
          <div className="flex items-start gap-4">
            <div className="min-w-0 flex-1">
              <div className="mb-2 flex items-center gap-2">
                <span className="rounded-full bg-primary px-2 py-0.5 text-[9px] font-bold uppercase tracking-[0.15em] text-primary-foreground">
                  {themeLabel}
                </span>
                <span className="text-[11px] text-muted-foreground/30">
                  {formatDate(article.published_at)}
                </span>
              </div>
              <h1
                className={cn(
                  "line-clamp-2 text-[18px] leading-[1.25] text-foreground/80 sm:text-[20px]",
                  spectral.className,
                )}
              >
                {article.title}
              </h1>
            </div>
            {article.thumbnail && (
              <div className="relative size-14 shrink-0 overflow-hidden rounded-lg sm:size-16">
                <Image
                  src={article.thumbnail}
                  alt=""
                  fill
                  className="object-cover"
                  sizes="64px"
                />
              </div>
            )}
          </div>
          <button
            type="button"
            onClick={() => setArticleCollapsed(false)}
            className="mt-3 flex items-center gap-1 text-[12px] text-muted-foreground/30 transition-colors hover:text-primary/60"
          >
            <ChevronDown className="size-3" />
            Ver artigo completo
          </button>
        </div>
      )}

      {/* ─── Full article content ─── */}
      <div
        className="grid transition-[grid-template-rows] duration-500 ease-out"
        style={{ gridTemplateRows: articleCollapsed ? "0fr" : "1fr" }}
      >
        <div className="overflow-hidden">
          {/* Header */}
          <header className="mb-8 animate-capital-reveal">
            {/* Category + theme */}
            <div className="mb-4 flex items-center gap-2.5">
              <span className="rounded-full bg-primary px-2.5 py-0.5 text-[9px] font-bold uppercase tracking-[0.15em] text-primary-foreground">
                {themeLabel}
              </span>
              {article.theme && article.theme !== article.macrotheme && (
                <span className="text-[12px] text-muted-foreground/40">
                  {article.theme}
                </span>
              )}
            </div>

            {/* Title */}
            <h1
              className={cn(
                "text-[26px] leading-[1.15] text-foreground sm:text-[32px] md:text-[36px]",
                spectral.className,
              )}
            >
              {article.title}
            </h1>

            {/* Meta row */}
            <div className="mt-4 flex flex-wrap items-center gap-3 text-[12px] text-muted-foreground/40">
              <time dateTime={article.published_at}>
                {formatDate(article.published_at)}
              </time>

              <span className="text-muted-foreground/15">&middot;</span>

              <button
                type="button"
                onClick={toggleLike}
                className={cn(
                  "flex items-center gap-1.5 transition-all duration-200",
                  article.liked
                    ? "text-red-500"
                    : "text-muted-foreground/30 hover:text-red-400",
                )}
              >
                <Heart
                  className={cn("size-3.5", article.liked && "fill-red-500")}
                />
                {article.like_count > 0 && <span>{article.like_count}</span>}
              </button>

              <span className="text-muted-foreground/15">&middot;</span>

              <ShareButtons
                title={article.title}
                macrotheme={article.macrotheme}
                year={article.year}
                month={article.month}
                day={article.day}
                slug={article.slug}
              />
            </div>

            {/* Title references — source pills */}
            {article.title_references?.length > 0 && (
              <div className="mt-4 flex flex-wrap items-center gap-1.5">
                <span className="text-[10px] text-muted-foreground/25">
                  Fontes:
                </span>
                {article.title_references.map((ref, i) => (
                  <a
                    key={i}
                    href={ref.source_news_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="rounded bg-muted/30 px-2 py-0.5 text-[10px] font-medium text-muted-foreground/50 transition-colors hover:bg-muted/50 hover:text-foreground/70"
                  >
                    {ref.source_name}
                  </a>
                ))}
              </div>
            )}
          </header>

          {/* Hero thumbnail */}
          {article.thumbnail && (
            <figure
              className="mb-8 animate-capital-reveal"
              style={{ animationDelay: "80ms" }}
            >
              <div className="relative aspect-[16/9] w-full overflow-hidden rounded-xl">
                <Image
                  src={article.thumbnail}
                  alt={article.title}
                  fill
                  className="object-cover"
                  sizes="(max-width: 768px) 100vw, 720px"
                  priority
                />
              </div>
              {article.thumbnail_meta?.source_name && (
                <figcaption className="mt-2 text-[10px] text-muted-foreground/30">
                  Imagem:{" "}
                  {article.thumbnail_meta.source_news_url ? (
                    <a
                      href={article.thumbnail_meta.source_news_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="underline underline-offset-2 hover:text-muted-foreground/50"
                    >
                      {article.thumbnail_meta.source_name}
                    </a>
                  ) : (
                    article.thumbnail_meta.source_name
                  )}
                </figcaption>
              )}
            </figure>
          )}

          {/* Article body */}
          <div
            className="animate-capital-reveal"
            style={{ animationDelay: "160ms" }}
          >
            {article.paragraphs.map((paragraph, i) => {
              if (isSubheading(paragraph)) {
                return (
                  <h2
                    key={i}
                    className={cn(
                      "mt-8 mb-3 text-[20px] leading-tight text-foreground sm:text-[22px]",
                      spectral.className,
                    )}
                  >
                    {paragraph.text}
                  </h2>
                );
              }

              return (
                <div key={i} className="mb-6">
                  <p className="text-[15px] leading-[1.75] text-foreground/80">
                    {paragraph.text}
                  </p>

                  {/* Paragraph references */}
                  {paragraph.references.length > 0 && (
                    <div className="mt-3 space-y-1.5">
                      {paragraph.references.map((src, j) => (
                        <ReferenceCard key={j} source={src} />
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* Collapse toggle — visible when article expanded + has messages */}
          {!articleCollapsed && hasMessages && (
            <button
              type="button"
              onClick={() => {
                setArticleCollapsed(true);
                window.scrollTo({ top: 0, behavior: "smooth" });
              }}
              className="mt-6 mb-2 flex items-center gap-1 text-[12px] text-muted-foreground/30 transition-colors hover:text-primary/60"
            >
              <ChevronUp className="size-3" />
              Recolher artigo
            </button>
          )}
        </div>
      </div>

      {/* ─── Chat ─── */}
      <ArticleChat article={article} onFirstMessage={handleChatStart} />

      {/* Divider */}
      <div className="my-10 h-px bg-border/20" />

      {/* Footer — back link */}
      <Link
        href="/news"
        className="inline-flex items-center gap-1.5 text-[12px] text-muted-foreground/40 transition-colors hover:text-foreground"
      >
        <ArrowLeft className="size-3" />
        Voltar para Klarifeed
      </Link>
    </article>
  );
}
