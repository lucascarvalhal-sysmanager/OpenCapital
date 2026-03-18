import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowLeft,
  Ban,
  BookOpen,
  CreditCard,
  HelpCircle,
  Lock,
  Package,
  Scale,
  Shield,
  Users,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { Button } from "@/components/ui/button";
import { getAllFaqCategories } from "@/lib/faq";

export const metadata: Metadata = {
  title: "FAQ — OpenCapital",
  description:
    "Perguntas frequentes sobre a plataforma OpenCapital. Cancelamento, pagamento, planos, seguranca, LGPD e mais.",
};

const CATEGORY_ICONS: Record<string, LucideIcon> = {
  "cancelamento-e-reembolso": Ban,
  "pagamento-e-cobranca": CreditCard,
  "meu-plano": Package,
  "primeiros-passos": BookOpen,
  "programa-de-indicacao": Users,
  "quem-somos": HelpCircle,
  "area-do-assinante": Lock,
  "dados-e-seguranca": Shield,
  "privacidade-e-lgpd": Scale,
};

export default function FaqIndexPage() {
  const categories = getAllFaqCategories();

  return (
    <main className="min-h-screen bg-background">
      {/* Nav */}
      <nav className="sticky top-0 z-50 border-b border-border bg-background/80 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-[1080px] items-center justify-between px-4 sm:px-6">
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

      <div className="mx-auto max-w-[1080px] px-4 py-8 sm:px-6 lg:py-12">
        {/* Back link */}
        <Link
          href="/"
          className="mb-8 inline-flex items-center gap-1.5 text-[12px] text-muted-foreground/40 transition-colors hover:text-foreground"
        >
          <ArrowLeft className="size-3" />
          Pagina inicial
        </Link>

        {/* Header */}
        <header className="mb-10 text-center">
          <p className="font-mono text-overline uppercase tracking-widest text-primary">
            Central de Ajuda
          </p>
          <h1 className="mt-3 text-[28px] leading-tight text-foreground sm:text-[36px]">
            Como podemos ajudar?
          </h1>
          <p className="mx-auto mt-3 max-w-md text-[15px] text-muted-foreground">
            Escolha um topico abaixo para encontrar respostas para as duvidas
            mais comuns.
          </p>
        </header>

        {/* Category grid */}
        <div className="stagger-children grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {categories.map((cat) => {
            const Icon = CATEGORY_ICONS[cat.slug] ?? HelpCircle;
            return (
              <Link
                key={cat.slug}
                href={`/faq/${cat.slug}`}
                className="group flex flex-col rounded-xl border border-border bg-card/30 p-5 transition-all duration-200 hover:border-primary/30 hover:shadow-glow"
              >
                <div className="flex size-10 items-center justify-center rounded-lg bg-primary/10 transition-colors group-hover:bg-primary/15">
                  <Icon className="size-5 text-primary" />
                </div>
                <h2 className="mt-4 text-[15px] font-semibold text-foreground">
                  {cat.title}
                </h2>
                <p className="mt-1.5 flex-1 text-[13px] leading-relaxed text-muted-foreground/45">
                  {cat.description}
                </p>
              </Link>
            );
          })}
        </div>

        {/* Divider */}
        <div className="my-10 h-px bg-border/20" />

        {/* Footer */}
        <div className="flex items-center justify-between">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 text-[12px] text-muted-foreground/40 transition-colors hover:text-foreground"
          >
            <ArrowLeft className="size-3" />
            Pagina inicial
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
