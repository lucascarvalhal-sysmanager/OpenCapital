import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, ExternalLink, LogIn, MessageCircle } from "lucide-react";

import { ShareButtons } from "@/components/news/ShareButtons";
import { Button } from "@/components/ui/button";
import { buildArticleJsonLd } from "@/lib/seo";

const MACROTHEME_LABELS: Record<string, string> = {
  equities: "Acoes",
  crypto: "Crypto",
  macro: "Macro",
  economy: "Economia",
  "fixed-income": "Renda Fixa",
  forex: "Forex",
};

interface ArticleReference {
  source_name: string;
  source_logo: string | null;
  source_news_title: string;
  source_news_url: string;
}

interface ArticleParagraph {
  text: string;
  references: ArticleReference[];
}

interface ArticleDetail {
  id: string;
  title: string;
  slug: string;
  macrotheme: string;
  theme: string;
  thumbnail: string | null;
  thumbnail_meta?: {
    source_name: string;
    source_news_url: string;
  } | null;
  published_at: string;
  paragraphs: ArticleParagraph[];
  title_references: ArticleReference[];
}

type PageParams = Promise<{
  macrotheme: string;
  year: string;
  month: string;
  day: string;
  slug: string;
}>;

async function fetchArticle(
  macrotheme: string,
  year: string,
  month: string,
  day: string,
  slug: string,
): Promise<ArticleDetail | null> {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL;
  if (!apiUrl) return null;

  try {
    const res = await fetch(
      `${apiUrl}/api/v1/news/${macrotheme}/${year}/${month}/${day}/${slug}`,
      { next: { revalidate: 300 } },
    );
    if (!res.ok) return null;
    const json = await res.json();
    return json.data ?? null;
  } catch {
    return null;
  }
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "long",
    year: "numeric",
  });
}

function isSubheading(p: ArticleParagraph): boolean {
  return p.text.length < 60 && p.references.length === 0;
}

export async function generateMetadata({
  params,
}: {
  params: PageParams;
}): Promise<Metadata> {
  const { macrotheme, year, month, day, slug } = await params;
  const article = await fetchArticle(macrotheme, year, month, day, slug);
  if (!article) {
    return { title: "Artigo nao encontrado — OpenCapital" };
  }

  const baseUrl = process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";
  const canonicalUrl = `${baseUrl}/artigo/${macrotheme}/${year}/${month}/${day}/${slug}`;
  const description = article.paragraphs[0]?.text?.slice(0, 160) ?? article.title;

  return {
    title: `${article.title} — OpenCapital`,
    description,
    alternates: {
      canonical: canonicalUrl,
    },
    openGraph: {
      title: article.title,
      description,
      type: "article",
      url: canonicalUrl,
      siteName: "OpenCapital",
      locale: "pt_BR",
      publishedTime: article.published_at,
      authors: ["OpenCapital"],
      images: article.thumbnail ? [article.thumbnail] : [`${baseUrl}/open-capital-mark.png`],
    },
    twitter: {
      card: "summary_large_image",
      title: article.title,
      description,
      images: article.thumbnail ? [article.thumbnail] : [`${baseUrl}/open-capital-mark.png`],
    },
  };
}

export default async function PublicArticlePage({
  params,
}: {
  params: PageParams;
}) {
  const { macrotheme, year, month, day, slug } = await params;
  const article = await fetchArticle(macrotheme, year, month, day, slug);

  if (!article) {
    notFound();
  }

  const themeLabel = MACROTHEME_LABELS[macrotheme] ?? macrotheme;
  const baseUrl = process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";
  const canonicalUrl = `${baseUrl}/artigo/${macrotheme}/${year}/${month}/${day}/${slug}`;
  const jsonLd = buildArticleJsonLd(article, canonicalUrl);

  return (
    <main className="min-h-screen bg-background">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />
      {/* Nav */}
      <nav className="sticky top-0 z-50 border-b border-border bg-background/80 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-[720px] items-center justify-between px-4 sm:px-6">
          <Link
            href="/"
            className="text-[13px] font-semibold tracking-tight text-foreground"
          >
            OpenCapital
          </Link>
          <div className="flex items-center gap-3">
            <Link href="/login">
              <Button variant="ghost" size="sm">
                Entrar
              </Button>
            </Link>
          </div>
        </div>
      </nav>

      <article className="mx-auto max-w-[720px] px-4 py-8 sm:px-6 lg:py-12">
        {/* Back link */}
        <Link
          href="/"
          className="mb-8 inline-flex items-center gap-1.5 text-[12px] text-muted-foreground/40 transition-colors hover:text-foreground"
        >
          <ArrowLeft className="size-3" />
          Pagina inicial
        </Link>

        {/* Header */}
        <header className="mb-8">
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

          <h1 className="text-[26px] leading-[1.15] text-foreground sm:text-[32px] md:text-[36px]">
            {article.title}
          </h1>

          <div className="mt-4 flex flex-wrap items-center gap-3 text-[12px] text-muted-foreground/40">
            <time dateTime={article.published_at}>
              {formatDate(article.published_at)}
            </time>

            <span className="text-muted-foreground/15">&middot;</span>

            <ShareButtons
              title={article.title}
              macrotheme={article.macrotheme}
              year={Number(year)}
              month={Number(month)}
              day={Number(day)}
              slug={slug}
            />
          </div>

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
          <figure className="mb-8">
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
        <div>
          {article.paragraphs.map((paragraph, i) => {
            if (isSubheading(paragraph)) {
              return (
                <h2
                  key={i}
                  className="mt-8 mb-3 text-[20px] leading-tight text-foreground sm:text-[22px]"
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

                {paragraph.references.length > 0 && (
                  <div className="mt-3 space-y-1.5">
                    {paragraph.references.map((src, j) => (
                      <a
                        key={j}
                        href={src.source_news_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="group/ref flex items-center gap-2.5 rounded-lg border border-border/15 bg-muted/15 px-3 py-2.5 text-[12px] transition-colors hover:border-primary/15 hover:bg-muted/30"
                      >
                        {src.source_logo && (
                          /* eslint-disable-next-line @next/next/no-img-element */
                          <img
                            src={src.source_logo}
                            alt=""
                            className="size-4 shrink-0 rounded-sm object-contain"
                          />
                        )}
                        <span className="shrink-0 font-medium text-muted-foreground/60">
                          {src.source_name}
                        </span>
                        <span className="text-muted-foreground/25">&mdash;</span>
                        <span className="line-clamp-1 text-foreground/60 group-hover/ref:text-foreground/80">
                          {src.source_news_title}
                        </span>
                        <ExternalLink className="ml-auto size-3 shrink-0 text-muted-foreground/25" />
                      </a>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* Chat CTA — redirects to login */}
        <div className="mt-10 rounded-xl border border-dashed border-border/30 bg-card/30 p-6 text-center">
          <MessageCircle className="mx-auto size-6 text-muted-foreground/30" />
          <p className="mt-3 text-[14px] text-muted-foreground/60">
            Converse com a IA sobre este artigo
          </p>
          <p className="mt-1 text-[12px] text-muted-foreground/30">
            Faca perguntas, aprofunde sua analise e obtenha insights personalizados.
          </p>
          <Link href="/login" className="mt-4 inline-block">
            <Button variant="outline" size="sm" className="gap-2">
              <LogIn className="size-3.5" />
              Entrar para conversar
            </Button>
          </Link>
        </div>

        {/* Divider */}
        <div className="my-10 h-px bg-border/20" />

        {/* Footer — back link */}
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-[12px] text-muted-foreground/40 transition-colors hover:text-foreground"
        >
          <ArrowLeft className="size-3" />
          Pagina inicial
        </Link>
      </article>
    </main>
  );
}
