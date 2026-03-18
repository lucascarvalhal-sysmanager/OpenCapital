import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, ChevronRight } from "lucide-react";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { FaqAccordion } from "@/components/faq/FaqAccordion";
import { Button } from "@/components/ui/button";
import { getAllFaqCategories, getFaqBySlug } from "@/lib/faq";

type PageParams = Promise<{ slug: string }>;

export async function generateMetadata({
  params,
}: {
  params: PageParams;
}): Promise<Metadata> {
  const { slug } = await params;
  const page = getFaqBySlug(slug);

  if (!page) {
    return { title: "FAQ — OpenCapital" };
  }

  return {
    title: `${page.title} — FAQ — OpenCapital`,
    description: page.description,
  };
}

export default async function FaqCategoryPage({
  params,
}: {
  params: PageParams;
}) {
  const { slug } = await params;
  const page = getFaqBySlug(slug);

  if (!page) {
    notFound();
  }

  const allCategories = getAllFaqCategories();
  const currentIdx = allCategories.findIndex((c) => c.slug === slug);
  const otherCategories = allCategories.filter((c) => c.slug !== slug);

  return (
    <main className="min-h-screen bg-background">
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

      <div className="mx-auto max-w-[720px] px-4 py-8 sm:px-6 lg:py-12">
        {/* Breadcrumb */}
        <div className="mb-8 flex items-center gap-2 text-[12px]">
          <Link
            href="/faq"
            className="text-muted-foreground/40 transition-colors hover:text-foreground"
          >
            FAQ
          </Link>
          <ChevronRight className="size-3 text-muted-foreground/20" />
          <span className="text-foreground/60">{page.title}</span>
        </div>

        {/* Header */}
        <header className="mb-8">
          <p className="font-mono text-overline uppercase tracking-widest text-primary">
            {allCategories[currentIdx]
              ? `${currentIdx + 1} de ${allCategories.length}`
              : "FAQ"}
          </p>
          <h1 className="mt-2 text-[26px] leading-tight text-foreground sm:text-[32px]">
            {page.title}
          </h1>
          <p className="mt-2 text-[14px] text-muted-foreground/50">
            {page.description}
          </p>
        </header>

        {/* Accordion */}
        <FaqAccordion content={page.content} />

        {/* Other categories */}
        <div className="mt-12">
          <p className="mb-4 text-[12px] font-semibold uppercase tracking-wider text-muted-foreground/30">
            Outros topicos
          </p>
          <div className="grid gap-2 sm:grid-cols-2">
            {otherCategories.map((cat) => (
              <Link
                key={cat.slug}
                href={`/faq/${cat.slug}`}
                className="group flex items-center justify-between rounded-lg border border-border/30 px-4 py-3 transition-all duration-200 hover:border-primary/20 hover:bg-card/30"
              >
                <span className="text-[13px] text-muted-foreground/60 transition-colors group-hover:text-foreground">
                  {cat.title}
                </span>
                <ChevronRight className="size-3.5 text-muted-foreground/15 transition-colors group-hover:text-primary" />
              </Link>
            ))}
          </div>
        </div>

        {/* Divider */}
        <div className="my-10 h-px bg-border/20" />

        {/* Footer */}
        <div className="flex items-center justify-between">
          <Link
            href="/faq"
            className="inline-flex items-center gap-1.5 text-[12px] text-muted-foreground/40 transition-colors hover:text-foreground"
          >
            <ArrowLeft className="size-3" />
            Voltar ao FAQ
          </Link>
          <OpenCapitalLogo
            className="inline-flex items-center gap-1.5"
            textClassName="text-[11px] font-semibold text-muted-foreground/30"
            markClassName="size-3 text-muted-foreground/30"
          />
        </div>
      </div>
    </main>
  );
}
