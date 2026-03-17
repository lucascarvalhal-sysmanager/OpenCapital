import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight,
  BarChart3,
  Brain,
  Camera,
  Layers,
  Newspaper,
  Shield,
  TrendingUp,
  Zap,
} from "lucide-react";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { HeroSearch } from "@/components/landing/HeroSearch";
import { MarketChart } from "@/components/landing/MarketChart";
import { MarketIndices } from "@/components/landing/MarketIndices";
import { MarketMovers } from "@/components/landing/MarketMovers";
import { TickerTape } from "@/components/landing/TickerTape";
import { PublicKlarifeedSection } from "@/components/news/PublicKlarifeedSection";
import { Button } from "@/components/ui/button";

/* ─── SEO Metadata ─── */

export const metadata: Metadata = {
  title: "OpenCapital — Infraestrutura de Inteligencia Financeira",
  description:
    "Agentes de IA para analise de mercado, cotacoes em tempo real, noticias financeiras e ferramentas de investimento. Ibovespa, dolar, cripto e acoes.",
  openGraph: {
    title: "OpenCapital — Infraestrutura de Inteligencia Financeira",
    description:
      "Agentes de IA para analise de mercado, cotacoes em tempo real, noticias financeiras e ferramentas de investimento.",
    type: "website",
    images: ["/open-capital-mark.png"],
  },
  twitter: {
    card: "summary_large_image",
    title: "OpenCapital — Infraestrutura de Inteligencia Financeira",
    description:
      "Agentes de IA para analise de mercado e cotacoes em tempo real.",
    images: ["/open-capital-mark.png"],
  },
};

/* ─── Constants ─── */

const HOTMART_URL = "https://pay.hotmart.com/PLACEHOLDER";

const AGENTS = [
  {
    icon: Camera,
    name: "Print & Trade",
    slug: "print-and-trade",
    description:
      "Envie um print de grafico e receba analise tecnica com pontos de entrada, stop loss e alvos. Leitura automatica de padroes, suportes e resistencias.",
    tags: ["Analise Tecnica", "Imagem", "Recomendacao"],
    color: "text-profit",
    bgColor: "bg-profit/10",
    borderColor: "border-profit/20",
  },
  {
    icon: Brain,
    name: "Image Analysis",
    slug: "image-analysis",
    description:
      "Analise avancada de graficos e documentos financeiros via IA multimodal. Suporte a texto e imagem combinados para contexto completo.",
    tags: ["Multimodal", "Graficos", "Documentos"],
    color: "text-info",
    bgColor: "bg-info/10",
    borderColor: "border-info/20",
  },
  {
    icon: Newspaper,
    name: "Klarifeed Assistant",
    slug: "klarifeed-assistant",
    description:
      "Assistente conversacional integrado ao feed de noticias. Pergunte sobre qualquer artigo e receba contexto, analise e correlacoes com o mercado.",
    tags: ["Noticias", "Conversacional", "Contexto"],
    color: "text-caution",
    bgColor: "bg-caution/10",
    borderColor: "border-caution/20",
  },
];

const CAPABILITIES = [
  {
    icon: TrendingUp,
    label: "Performance vs CDI",
    detail: "Rentabilidade comparada ao benchmark",
  },
  {
    icon: Shield,
    label: "Gestao de Risco",
    detail: "Exposicao, drawdown e limites",
  },
  {
    icon: Layers,
    label: "Open Finance",
    detail: "Conexao via Pluggy",
  },
  {
    icon: BarChart3,
    label: "Dados ao Vivo",
    detail: "Cotacoes e indices em tempo real",
  },
  {
    icon: Zap,
    label: "Latencia < 50ms",
    detail: "Infraestrutura otimizada",
  },
  {
    icon: Brain,
    label: "Agentes de IA",
    detail: "Analise e execucao autonoma",
  },
];

/* ─── Page ─── */

export default async function HomePage() {
  const cookieStore = await cookies();
  const authToken = cookieStore.get("auth_token")?.value;
  if (authToken) {
    const role = cookieStore.get("user_role")?.value;
    if (role === "admin") redirect("/admin");
    if (role === "operador") redirect("/operator");
    redirect("/dashboard");
  }

  return (
    <main className="min-h-screen bg-background">
      {/* ═══ TICKER TAPE ═══ */}
      <TickerTape />

      {/* ═══ NAV ═══ */}
      <nav className="sticky top-0 z-[200] border-b border-border bg-background/80 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4 sm:px-6">
          <OpenCapitalLogo
            className="inline-flex items-center gap-2"
            textClassName="text-base font-semibold tracking-tight text-foreground"
            markClassName="size-5 text-signal-green"
          />

          <div className="hidden items-center gap-6 sm:flex">
            <a
              href="#mercado"
              className="text-data text-muted-foreground transition-colors hover:text-foreground"
            >
              Mercado
            </a>
            <a
              href="#agentes"
              className="text-data text-muted-foreground transition-colors hover:text-foreground"
            >
              Agentes
            </a>
            <a
              href="#noticias"
              className="text-data text-muted-foreground transition-colors hover:text-foreground"
            >
              Noticias
            </a>
            <Link
              href="/faq"
              className="text-data text-muted-foreground transition-colors hover:text-foreground"
            >
              FAQ
            </Link>
          </div>

          <div className="flex items-center gap-3">
            <Link href="/login">
              <Button variant="ghost" size="sm">
                Entrar
              </Button>
            </Link>
            <a href={HOTMART_URL} target="_blank" rel="noopener noreferrer">
              <Button size="sm">Acessar plataforma</Button>
            </a>
          </div>
        </div>
      </nav>

      {/* ═══ HERO ═══ */}
      <section className="relative overflow-hidden border-b border-border/50">
        <div className="absolute inset-0 texture-dot-grid" />

        <div className="relative mx-auto max-w-7xl px-4 pb-12 pt-14 sm:px-6 sm:pb-14 sm:pt-16">
          <div className="animate-capital-reveal">
            <div className="flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between">
              <div className="max-w-2xl">
                <p className="font-mono text-overline uppercase tracking-widest text-primary">
                  Infraestrutura Financeira
                </p>
                <h1 className="mt-3 text-h1 leading-tight text-foreground sm:text-display">
                  Agentes de IA para
                  <br />
                  analise de mercado
                </h1>
                <p className="mt-4 max-w-lg text-[15px] leading-relaxed text-muted-foreground">
                  Ferramentas de inteligencia artificial integradas a dados de
                  mercado em tempo real. Analise tecnica, gestao de risco e
                  noticias financeiras em uma unica plataforma.
                </p>
              </div>

              <div className="w-full max-w-xl shrink-0 lg:w-[420px]">
                <HeroSearch />
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {["IBOV", "S&P 500", "BTC", "USD/BRL", "PETR4", "VALE3"].map(
                    (label) => (
                      <span
                        key={label}
                        className="rounded border border-border/50 px-2 py-0.5 font-mono text-[10px] text-muted-foreground/25"
                      >
                        {label}
                      </span>
                    ),
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* Capabilities bar */}
          <div className="mt-10 grid grid-cols-2 gap-x-6 gap-y-3 border-t border-border/50 pt-6 sm:grid-cols-3 lg:grid-cols-6">
            {CAPABILITIES.map((cap) => (
              <div key={cap.label} className="flex items-center gap-2.5">
                <cap.icon className="size-3.5 shrink-0 text-primary/60" />
                <div>
                  <p className="text-[12px] font-medium text-foreground/70">
                    {cap.label}
                  </p>
                  <p className="text-[10px] text-muted-foreground/30">
                    {cap.detail}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ═══ INDICES ═══ */}
      <section id="mercado" className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
        <MarketIndices />
      </section>

      {/* ═══ CHART + MOVERS ═══ */}
      <section className="mx-auto max-w-7xl px-4 pb-12 sm:px-6">
        <div className="mb-6 flex items-end justify-between">
          <div>
            <p className="text-overline uppercase tracking-wider text-primary">
              Mercado Hoje
            </p>
            <h2 className="mt-1 text-h3 text-foreground">Visao geral</h2>
          </div>
          <span className="hidden font-mono text-[10px] text-muted-foreground/20 sm:block">
            Dados demonstrativos
          </span>
        </div>

        <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
          <MarketChart />
          <MarketMovers />
        </div>
      </section>

      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="divider-gradient" />
      </div>

      {/* ═══ AGENTES DE IA ═══ */}
      <section id="agentes" className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="mb-10 max-w-2xl">
          <p className="text-overline uppercase tracking-wider text-primary">
            Agentes
          </p>
          <h2 className="mt-2 text-h2 text-foreground">
            Ferramentas de IA disponiveis
          </h2>
          <p className="mt-3 text-[15px] text-muted-foreground">
            Cada agente e especializado em um tipo de analise. Envie dados,
            receba recomendacoes estruturadas. Acesso disponivel para
            assinantes.
          </p>
        </div>

        <div className="grid gap-4 lg:grid-cols-3">
          {AGENTS.map((agent) => (
            <div
              key={agent.slug}
              className={`group rounded-xl border ${agent.borderColor} bg-card/30 p-6 transition-all duration-300 hover:shadow-glow`}
            >
              <div
                className={`flex size-10 items-center justify-center rounded-lg ${agent.bgColor}`}
              >
                <agent.icon className={`size-5 ${agent.color}`} />
              </div>

              <h3 className="mt-4 text-[16px] font-semibold text-foreground">
                {agent.name}
              </h3>

              <p className="mt-2 text-[13px] leading-relaxed text-muted-foreground/60">
                {agent.description}
              </p>

              <div className="mt-4 flex flex-wrap gap-1.5">
                {agent.tags.map((tag) => (
                  <span
                    key={tag}
                    className="rounded border border-border/50 px-2 py-0.5 text-[10px] font-medium text-muted-foreground/35"
                  >
                    {tag}
                  </span>
                ))}
              </div>

              <div className="mt-5 border-t border-border/30 pt-4">
                <Link
                  href="/login"
                  className="inline-flex items-center gap-1.5 text-[12px] font-medium text-primary/70 transition-colors hover:text-primary"
                >
                  Acessar agente
                  <ArrowRight className="size-3" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      </section>

      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="divider-dashed" />
      </div>

      {/* ═══ KLARIFEED ═══ */}
      <section id="noticias" className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="mb-2 max-w-2xl">
          <p className="text-overline uppercase tracking-wider text-primary">
            Klarifeed
          </p>
          <h2 className="mt-2 text-h2 text-foreground">
            Noticias financeiras por IA
          </h2>
          <p className="mt-3 text-[15px] text-muted-foreground">
            Feed gerado por inteligencia artificial a partir de fontes oficiais.
            Artigos sintetizados com referencias e contexto de mercado.
          </p>
        </div>

        <PublicKlarifeedSection />
      </section>

      {/* ═══ FOOTER ═══ */}
      <footer className="border-t border-border bg-card/30">
        <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
          <div className="grid gap-8 sm:grid-cols-3">
            {/* Brand */}
            <div>
              <OpenCapitalLogo
                className="inline-flex items-center gap-2"
                textClassName="text-[14px] font-semibold tracking-tight text-foreground"
                markClassName="size-4 text-signal-green"
              />
              <p className="mt-3 max-w-xs text-[12px] leading-relaxed text-muted-foreground/40">
                Infraestrutura de inteligencia artificial para analise e
                operacao no mercado financeiro.
              </p>
            </div>

            {/* Links */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="mb-3 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground/30">
                  Plataforma
                </p>
                <div className="flex flex-col gap-2">
                  <Link
                    href="/login"
                    className="text-[12px] text-muted-foreground/50 transition-colors hover:text-foreground"
                  >
                    Login
                  </Link>
                  <a
                    href={HOTMART_URL}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-[12px] text-muted-foreground/50 transition-colors hover:text-foreground"
                  >
                    Assinar
                  </a>
                  <Link
                    href="/faq"
                    className="text-[12px] text-muted-foreground/50 transition-colors hover:text-foreground"
                  >
                    FAQ
                  </Link>
                </div>
              </div>
              <div>
                <p className="mb-3 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground/30">
                  Recursos
                </p>
                <div className="flex flex-col gap-2">
                  <a
                    href="#mercado"
                    className="text-[12px] text-muted-foreground/50 transition-colors hover:text-foreground"
                  >
                    Mercado
                  </a>
                  <a
                    href="#agentes"
                    className="text-[12px] text-muted-foreground/50 transition-colors hover:text-foreground"
                  >
                    Agentes de IA
                  </a>
                  <a
                    href="#noticias"
                    className="text-[12px] text-muted-foreground/50 transition-colors hover:text-foreground"
                  >
                    Klarifeed
                  </a>
                </div>
              </div>
            </div>

            {/* Status */}
            <div className="sm:text-right">
              <p className="mb-3 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground/30">
                Status
              </p>
              <div className="flex flex-col gap-2 sm:items-end">
                <div className="flex items-center gap-2">
                  <span className="size-1.5 rounded-full bg-profit" />
                  <span className="font-mono text-[11px] text-muted-foreground/40">
                    Operacional
                  </span>
                </div>
                <span className="font-mono text-[10px] text-muted-foreground/20">
                  Uptime 99.9% &bull; Latencia &lt;50ms
                </span>
              </div>
            </div>
          </div>

          <div className="mt-8 border-t border-border/30 pt-6">
            <span className="font-mono text-[10px] text-muted-foreground/20">
              &copy; 2026 OpenCapital. Todos os direitos reservados.
            </span>
          </div>
        </div>
      </footer>
    </main>
  );
}
