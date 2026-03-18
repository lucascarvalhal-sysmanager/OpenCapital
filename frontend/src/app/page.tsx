import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight,
  BarChart3,
  Brain,
  Camera,
  CheckCircle2,
  Layers,
  Lock,
  Newspaper,
  Shield,
  Sparkles,
  TrendingUp,
  Users,
  Zap,
} from "lucide-react";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { LandingNav } from "@/components/landing/LandingNav";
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

/* Hero background images — Unsplash (free, no attribution required for hotlinking) */
const HERO_IMAGES = {
  main: "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=1920&q=80&auto=format",
  agents: "https://images.unsplash.com/photo-1677442136019-21780ecad995?w=1920&q=80&auto=format",
  news: "https://images.unsplash.com/photo-1504711434969-e33886168d9c?w=1920&q=80&auto=format",
  cta: "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?w=1920&q=80&auto=format",
};

const AGENTS = [
  {
    icon: Camera,
    name: "Print & Trade",
    slug: "print-and-trade",
    description:
      "Envie um print de grafico e receba analise tecnica com pontos de entrada, stop loss e alvos.",
    tags: ["Analise Tecnica", "Imagem"],
    color: "text-profit",
    bgColor: "bg-profit/10",
    borderColor: "border-profit/20",
  },
  {
    icon: Brain,
    name: "Image Analysis",
    slug: "image-analysis",
    description:
      "Analise avancada de graficos e documentos financeiros via IA multimodal.",
    tags: ["Multimodal", "Graficos"],
    color: "text-info",
    bgColor: "bg-info/10",
    borderColor: "border-info/20",
  },
  {
    icon: Newspaper,
    name: "Klarifeed Assistant",
    slug: "klarifeed-assistant",
    description:
      "Assistente conversacional integrado ao feed de noticias. Contexto e correlacoes de mercado.",
    tags: ["Noticias", "Conversacional"],
    color: "text-caution",
    bgColor: "bg-caution/10",
    borderColor: "border-caution/20",
  },
];

const CAPABILITIES = [
  { icon: TrendingUp, label: "Performance vs CDI" },
  { icon: Shield, label: "Gestao de Risco" },
  { icon: Layers, label: "Open Finance" },
  { icon: BarChart3, label: "Dados ao Vivo" },
  { icon: Zap, label: "Latencia < 50ms" },
  { icon: Brain, label: "Agentes de IA" },
];

const PLAN_FEATURES = [
  "Acesso a todos os agentes de IA",
  "Dados de mercado em tempo real",
  "Conexao via Open Finance",
  "Feed de noticias Klarifeed ilimitado",
  "Analise tecnica por imagem",
];

const STATS = [
  { value: "3", label: "Agentes de IA", suffix: "" },
  { value: "50", label: "Latencia media", suffix: "ms" },
  { value: "24/7", label: "Monitoramento", suffix: "" },
  { value: "100", label: "Fontes de noticias", suffix: "+" },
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
      <LandingNav />

      {/* ═══════════════════════════════════════════════════════════════
          HERO — Trading screens background + commercial CTA
      ═══════════════════════════════════════════════════════════════ */}
      <section className="relative overflow-hidden">
        {/* Background image */}
        <div
          className="absolute inset-0 bg-cover bg-center bg-no-repeat"
          style={{ backgroundImage: `url("${HERO_IMAGES.main}")` }}
        />
        {/* Dark overlay with green tint */}
        <div className="absolute inset-0 bg-gradient-to-b from-background/95 via-background/85 to-background" />
        {/* Green radial accent */}
        <div
          className="pointer-events-none absolute -top-20 left-1/3 h-[500px] w-[800px]"
          style={{
            background: "radial-gradient(ellipse, rgba(28,124,84,0.1) 0%, transparent 70%)",
          }}
        />

        <div className="relative mx-auto max-w-7xl px-4 py-12 sm:px-6 sm:py-16">
          <div className="animate-capital-reveal">
            <div className="grid gap-8 md:grid-cols-[1fr_360px] md:items-start">
              {/* Left — headline */}
              <div>
                <div className="inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/5 px-3 py-1 backdrop-blur-sm">
                  <Sparkles className="size-3 text-primary" />
                  <span className="text-[11px] font-semibold text-primary">
                    Tecnologia de ponta para investidores
                  </span>
                </div>

                <h1 className="mt-4 text-[32px] font-bold leading-[1.08] text-foreground sm:text-[44px]">
                  Invista com
                  <br />
                  <span className="bg-gradient-to-r from-signal-green via-mint-glow to-signal-green bg-clip-text text-transparent">
                    inteligencia artificial
                  </span>
                </h1>
                <p className="mt-4 max-w-lg text-[14px] leading-relaxed text-muted-foreground/70">
                  Pare de operar no escuro. Nossa plataforma usa agentes de IA
                  para analisar graficos, monitorar o mercado e gerar
                  recomendacoes em tempo real — tudo em um so lugar.
                </p>

                {/* Capabilities */}
                <div className="mt-5 flex flex-wrap gap-2">
                  {CAPABILITIES.map((cap) => (
                    <span
                      key={cap.label}
                      className="inline-flex items-center gap-1.5 rounded-md border border-white/[0.08] bg-white/[0.03] px-2.5 py-1 text-[10px] font-medium text-foreground/50 backdrop-blur-sm"
                    >
                      <cap.icon className="size-3 text-primary/60" />
                      {cap.label}
                    </span>
                  ))}
                </div>

                {/* Stats */}
                <div className="mt-6 grid grid-cols-4 gap-4 border-t border-white/[0.06] pt-5">
                  {STATS.map((stat) => (
                    <div key={stat.label}>
                      <p className="font-mono text-[20px] font-bold text-foreground">
                        {stat.value}
                        <span className="text-[12px] text-primary/60">{stat.suffix}</span>
                      </p>
                      <p className="text-[10px] text-muted-foreground/40">{stat.label}</p>
                    </div>
                  ))}
                </div>
              </div>

              {/* Right — CTA card */}
              <div className="relative">
                <div
                  className="pointer-events-none absolute -inset-4 -z-10 rounded-3xl opacity-50"
                  style={{
                    background: "radial-gradient(ellipse at center, rgba(28,124,84,0.15) 0%, transparent 70%)",
                  }}
                />
                <div className="overflow-hidden rounded-2xl border border-white/[0.08] bg-background/70 backdrop-blur-xl">
                  <div className="h-1 bg-gradient-to-r from-transparent via-signal-green to-transparent" />
                  <div className="p-6">
                    <div className="mb-1 flex items-center gap-2">
                      <Lock className="size-3.5 text-primary/60" />
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-primary/60">
                        Acesso exclusivo
                      </p>
                    </div>
                    <p className="text-[18px] font-bold text-foreground">
                      Comece a investir com IA
                    </p>
                    <p className="mt-1 text-[12px] text-muted-foreground/50">
                      Acesse agentes de IA, dados em tempo real e ferramentas
                      profissionais de analise.
                    </p>

                    <div className="mt-5 space-y-2.5">
                      {PLAN_FEATURES.map((feature) => (
                        <div key={feature} className="flex items-center gap-2.5">
                          <CheckCircle2 className="size-3.5 shrink-0 text-profit/60" />
                          <span className="text-[12px] text-muted-foreground/70">{feature}</span>
                        </div>
                      ))}
                    </div>

                    <div className="mt-6 space-y-2.5">
                      <a
                        href={HOTMART_URL}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="block"
                      >
                        <Button size="default" className="w-full gap-2 text-[13px] font-bold shadow-[0_4px_24px_rgba(28,124,84,0.35)]">
                          Quero acessar a plataforma
                          <ArrowRight className="size-4" />
                        </Button>
                      </a>
                      <Link href="/login" className="block">
                        <Button variant="ghost" size="sm" className="w-full text-[12px] text-muted-foreground/40">
                          Ja sou assinante — Entrar
                        </Button>
                      </Link>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ═══════════════════════════════════════════════════════════════
          MARKET DATA — clean section, no hero bg needed
      ═══════════════════════════════════════════════════════════════ */}
      <section id="mercado" className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        <MarketIndices />

        <div className="mt-4 flex items-end justify-between">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-wider text-primary">
              Mercado Hoje
            </p>
            <h2 className="mt-0.5 text-[18px] font-semibold text-foreground">
              Visao geral
            </h2>
          </div>
          <span className="hidden font-mono text-[10px] text-muted-foreground/20 sm:block">
            Dados demonstrativos
          </span>
        </div>

        <div className="mt-3 grid gap-3 lg:grid-cols-[1.4fr_1fr]">
          <MarketChart />
          <MarketMovers />
        </div>
      </section>

      {/* ═══════════════════════════════════════════════════════════════
          AGENTES DE IA — AI/technology hero background
      ═══════════════════════════════════════════════════════════════ */}
      <section id="agentes" className="relative overflow-hidden">
        {/* Background image — AI/circuit theme */}
        <div
          className="absolute inset-0 bg-cover bg-center bg-no-repeat"
          style={{ backgroundImage: `url("${HERO_IMAGES.agents}")` }}
        />
        <div className="absolute inset-0 bg-gradient-to-b from-background via-background/90 to-background" />

        <div className="relative mx-auto max-w-7xl px-4 py-12 sm:px-6 sm:py-14">
          <div className="mb-6 max-w-xl">
            <p className="font-mono text-[10px] uppercase tracking-wider text-primary">
              Agentes
            </p>
            <h2 className="mt-1 text-[24px] font-bold text-foreground sm:text-[28px]">
              IA que trabalha por voce
            </h2>
            <p className="mt-2 text-[13px] leading-relaxed text-muted-foreground/50">
              Cada agente e especializado em um tipo de analise. Envie dados,
              receba recomendacoes estruturadas — sem precisar de experiencia.
            </p>
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            {AGENTS.map((agent) => (
              <div
                key={agent.slug}
                className={`group rounded-xl border ${agent.borderColor} bg-background/60 p-4 backdrop-blur-md transition-all duration-200 hover:bg-background/80 hover:shadow-glow`}
              >
                <div className="flex items-center gap-3">
                  <div
                    className={`flex size-8 items-center justify-center rounded-lg ${agent.bgColor}`}
                  >
                    <agent.icon className={`size-4 ${agent.color}`} />
                  </div>
                  <div className="min-w-0 flex-1">
                    <h3 className="text-[14px] font-semibold text-foreground">
                      {agent.name}
                    </h3>
                    <div className="flex gap-1">
                      {agent.tags.map((tag) => (
                        <span
                          key={tag}
                          className="text-[9px] font-medium text-muted-foreground/30"
                        >
                          {tag}
                        </span>
                      ))}
                    </div>
                  </div>
                  <Lock className="size-3.5 text-muted-foreground/15" />
                </div>
                <p className="mt-2.5 text-[12px] leading-relaxed text-muted-foreground/50">
                  {agent.description}
                </p>
                <div className="mt-3 border-t border-border/20 pt-2.5">
                  <span className="text-[10px] font-medium text-primary/40">
                    Disponivel para assinantes
                  </span>
                </div>
              </div>
            ))}
          </div>

          {/* Mini CTA */}
          <div className="mt-6 text-center">
            <a href={HOTMART_URL} target="_blank" rel="noopener noreferrer">
              <Button variant="outline" size="sm" className="gap-2 border-primary/20 text-[12px] backdrop-blur-sm">
                Desbloquear todos os agentes
                <ArrowRight className="size-3.5" />
              </Button>
            </a>
          </div>
        </div>
      </section>

      {/* ═══════════════════════════════════════════════════════════════
          KLARIFEED — newsroom hero background
      ═══════════════════════════════════════════════════════════════ */}
      <section id="noticias" className="relative overflow-hidden">
        {/* Background image — newsroom/digital journalism */}
        <div
          className="absolute inset-0 bg-cover bg-center bg-no-repeat"
          style={{ backgroundImage: `url("${HERO_IMAGES.news}")` }}
        />
        <div className="absolute inset-0 bg-gradient-to-b from-background via-background/92 to-background" />

        <div className="relative mx-auto max-w-7xl px-4 py-12 sm:px-6 sm:py-14">
          <div className="mb-2 max-w-xl">
            <p className="font-mono text-[10px] uppercase tracking-wider text-primary">
              Klarifeed
            </p>
            <h2 className="mt-1 text-[24px] font-bold text-foreground sm:text-[28px]">
              Noticias financeiras por IA
            </h2>
            <p className="mt-2 text-[13px] text-muted-foreground/50">
              Feed gerado por IA a partir de fontes oficiais. Artigos sintetizados
              com referencias e contexto de mercado.
            </p>
          </div>

          <PublicKlarifeedSection />
        </div>
      </section>

      {/* ═══════════════════════════════════════════════════════════════
          FINAL CTA — city skyline hero background
      ═══════════════════════════════════════════════════════════════ */}
      <section className="relative overflow-hidden">
        {/* Background image — corporate skyline */}
        <div
          className="absolute inset-0 bg-cover bg-center bg-no-repeat"
          style={{ backgroundImage: `url("${HERO_IMAGES.cta}")` }}
        />
        <div className="absolute inset-0 bg-gradient-to-b from-background/90 via-background/80 to-background/95" />
        {/* Green accent glow */}
        <div
          className="pointer-events-none absolute bottom-0 left-1/2 h-[300px] w-[600px] -translate-x-1/2"
          style={{
            background: "radial-gradient(ellipse, rgba(28,124,84,0.12) 0%, transparent 70%)",
          }}
        />

        <div className="relative mx-auto max-w-7xl px-4 py-16 text-center sm:px-6 sm:py-20">
          <div className="inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/5 px-3 py-1 backdrop-blur-sm">
            <Users className="size-3 text-primary" />
            <span className="text-[11px] font-semibold text-primary">
              Junte-se aos investidores inteligentes
            </span>
          </div>

          <h2 className="mx-auto mt-4 max-w-xl text-[28px] font-bold leading-tight text-foreground sm:text-[36px]">
            Pare de perder oportunidades.
            <br />
            <span className="bg-gradient-to-r from-signal-green via-mint-glow to-signal-green bg-clip-text text-transparent">
              Comece agora.
            </span>
          </h2>
          <p className="mx-auto mt-3 max-w-md text-[13px] text-muted-foreground/60">
            Acesso completo a agentes de IA, dados em tempo real, analise tecnica
            automatizada e feed de noticias financeiras.
          </p>

          <div className="mt-8 flex flex-col items-center gap-3 sm:flex-row sm:justify-center">
            <a href={HOTMART_URL} target="_blank" rel="noopener noreferrer">
              <Button size="lg" className="gap-2 text-[14px] font-bold shadow-[0_4px_24px_rgba(28,124,84,0.4)]">
                Quero acessar a plataforma
                <ArrowRight className="size-4" />
              </Button>
            </a>
            <Link href="/login">
              <Button variant="ghost" size="sm" className="text-[12px] text-muted-foreground/50">
                Ja sou assinante
              </Button>
            </Link>
          </div>

          {/* Trust signals */}
          <div className="mx-auto mt-10 flex flex-wrap items-center justify-center gap-5 sm:gap-8">
            <div className="flex items-center gap-1.5">
              <Shield className="size-3.5 text-primary/50" />
              <span className="text-[10px] text-muted-foreground/40">Dados criptografados</span>
            </div>
            <div className="flex items-center gap-1.5">
              <Lock className="size-3.5 text-primary/50" />
              <span className="text-[10px] text-muted-foreground/40">Pagamento seguro via Hotmart</span>
            </div>
            <div className="flex items-center gap-1.5">
              <Zap className="size-3.5 text-primary/50" />
              <span className="text-[10px] text-muted-foreground/40">Acesso imediato</span>
            </div>
          </div>
        </div>
      </section>

      {/* ═══ FOOTER ═══ */}
      <footer className="border-t border-border bg-card/20">
        <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
          <div className="flex flex-col gap-6 sm:flex-row sm:items-start sm:justify-between">
            <div>
              <OpenCapitalLogo
                className="inline-flex items-center gap-1.5"
                textClassName="text-[13px] font-semibold tracking-tight text-foreground"
                markClassName="size-3.5 text-signal-green"
              />
              <p className="mt-2 max-w-xs text-[11px] leading-relaxed text-muted-foreground/35">
                Infraestrutura de IA para analise e operacao no mercado
                financeiro.
              </p>
            </div>

            <div className="flex gap-10">
              <div>
                <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/25">
                  Plataforma
                </p>
                <div className="flex flex-col gap-1.5">
                  <Link
                    href="/login"
                    className="text-[11px] text-muted-foreground/45 transition-colors hover:text-foreground"
                  >
                    Login
                  </Link>
                  <a
                    href={HOTMART_URL}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-[11px] text-muted-foreground/45 transition-colors hover:text-foreground"
                  >
                    Assinar
                  </a>
                  <Link
                    href="/faq"
                    className="text-[11px] text-muted-foreground/45 transition-colors hover:text-foreground"
                  >
                    FAQ
                  </Link>
                </div>
              </div>
              <div>
                <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/25">
                  Recursos
                </p>
                <div className="flex flex-col gap-1.5">
                  <a
                    href="#mercado"
                    className="text-[11px] text-muted-foreground/45 transition-colors hover:text-foreground"
                  >
                    Mercado
                  </a>
                  <a
                    href="#agentes"
                    className="text-[11px] text-muted-foreground/45 transition-colors hover:text-foreground"
                  >
                    Agentes de IA
                  </a>
                  <a
                    href="#noticias"
                    className="text-[11px] text-muted-foreground/45 transition-colors hover:text-foreground"
                  >
                    Klarifeed
                  </a>
                </div>
              </div>
            </div>

            <div className="sm:text-right">
              <div className="flex items-center gap-2 sm:justify-end">
                <span className="size-1.5 rounded-full bg-profit" />
                <span className="font-mono text-[10px] text-muted-foreground/40">
                  Operacional
                </span>
              </div>
              <span className="font-mono text-[9px] text-muted-foreground/20">
                Uptime 99.9%
              </span>
            </div>
          </div>

          <div className="mt-5 border-t border-border/20 pt-4">
            <span className="font-mono text-[9px] text-muted-foreground/20">
              &copy; 2026 OpenCapital. Todos os direitos reservados.
            </span>
          </div>
        </div>
      </footer>
    </main>
  );
}
