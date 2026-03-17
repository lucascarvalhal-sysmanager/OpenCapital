import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowUpRight,
  BarChart3,
  Brain,
  CandlestickChart,
  CircleDollarSign,
  Globe,
  Layers,
  LineChart,
  Link2,
  Newspaper,
  PieChart,
  Shield,
  Target,
  TrendingUp,
  Zap,
} from "lucide-react";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { Button } from "@/components/ui/button";

/* ─── SEO Metadata ─── */

export const metadata: Metadata = {
  title: "OpenCapital — A infraestrutura para a nova inteligencia financeira",
  description:
    "Agentes de IA que analisam, decidem e executam operacoes em tempo real. Acompanhe performance, gestao de risco e noticias financeiras.",
  openGraph: {
    title: "OpenCapital — A infraestrutura para a nova inteligencia financeira",
    description:
      "Agentes de IA que analisam, decidem e executam operacoes em tempo real. Acompanhe performance, gestao de risco e noticias financeiras.",
    type: "website",
    images: ["/open-capital-mark.png"],
  },
  twitter: {
    card: "summary_large_image",
    title: "OpenCapital — A infraestrutura para a nova inteligencia financeira",
    description:
      "Agentes de IA que analisam, decidem e executam operacoes em tempo real.",
    images: ["/open-capital-mark.png"],
  },
};

/* ─── Constants ─── */

const HOTMART_URL = "https://pay.hotmart.com/PLACEHOLDER";

const STATS = [
  { value: "99.9%", label: "Uptime" },
  { value: "<50ms", label: "Latencia" },
  { value: "24/7", label: "Operacao" },
  { value: "3", label: "Agentes IA" },
];

const MARKETS = [
  { icon: CandlestickChart, title: "B3", description: "Acoes, opcoes e futuros da bolsa brasileira" },
  { icon: LineChart, title: "Indices", description: "Ibovespa, S&P 500 e indices globais" },
  { icon: CircleDollarSign, title: "Cripto", description: "Bitcoin, Ethereum e principais criptomoedas" },
  { icon: Shield, title: "Renda Fixa", description: "CDB, LCI, LCA, Tesouro Direto e debentures" },
  { icon: PieChart, title: "Fundos", description: "Fundos multimercado, acoes e renda fixa" },
  { icon: BarChart3, title: "ETFs", description: "Fundos de indice negociados em bolsa" },
];

const FEATURES = [
  {
    icon: Brain,
    title: "Inteligencia Artificial",
    description: "Agentes autonomos que analisam, decidem e executam operacoes em tempo real.",
  },
  {
    icon: TrendingUp,
    title: "Performance vs CDI",
    description: "Acompanhe sua rentabilidade comparada ao benchmark em qualquer periodo.",
  },
  {
    icon: Shield,
    title: "Gestao de Risco",
    description: "Monitoramento continuo de exposicao, drawdown e limites operacionais.",
  },
  {
    icon: Zap,
    title: "Baixa Latencia",
    description: "Infraestrutura otimizada para execucao em menos de 50ms.",
  },
  {
    icon: BarChart3,
    title: "Dados em Tempo Real",
    description: "Integracao direta com B3, indices e cripto com atualizacao continua.",
  },
  {
    icon: Target,
    title: "Acertividade Medida",
    description: "Metricas transparentes de acertos sobre recomendacoes finalizadas.",
  },
];

const STEPS = [
  {
    num: "01",
    title: "Conecte",
    description: "Vincule suas contas de investimento via Open Finance. Seus dados chegam em segundos.",
    icon: Link2,
  },
  {
    num: "02",
    title: "Acompanhe",
    description: "Dashboard em tempo real com performance, historico e noticias correlacionadas a sua carteira.",
    icon: LineChart,
  },
  {
    num: "03",
    title: "Otimize",
    description: "Agentes de IA analisam seus ativos e entregam recomendacoes baseadas em dados.",
    icon: Zap,
  },
];

/* ─── Page ─── */

export default async function HomePage() {
  // Redirect authenticated users to their home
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
      {/* ═══ NAV ═══ */}
      <nav className="sticky top-0 z-[200] border-b border-border bg-background/80 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-6">
          <OpenCapitalLogo
            className="inline-flex items-center gap-2"
            textClassName="text-base font-semibold tracking-tight text-foreground"
            markClassName="size-5 text-signal-green"
          />
          <div className="flex items-center gap-3">
            <Link href="/faq" className="hidden text-data text-muted-foreground transition-colors hover:text-foreground sm:block">
              FAQ
            </Link>
            <Link href="/login">
              <Button variant="ghost" size="sm">Entrar</Button>
            </Link>
            <a href={HOTMART_URL} target="_blank" rel="noopener noreferrer">
              <Button size="sm">Assinar</Button>
            </a>
          </div>
        </div>
      </nav>

      {/* ═══ HERO ═══ */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 texture-dot-grid" />
        <div
          className="absolute inset-0 opacity-30"
          style={{ background: "var(--gradient-surface)" }}
        />

        <div className="relative mx-auto max-w-6xl px-6 pb-20 pt-24 text-center">
          <div className="animate-capital-reveal">
            <OpenCapitalLogo
              className="inline-flex items-center justify-center gap-3"
              textClassName="text-display font-bold tracking-tight text-foreground sm:text-hero"
              markClassName="size-8 text-signal-green sm:size-10"
            />

            <p className="mx-auto mt-6 max-w-2xl text-body-lg text-muted-foreground">
              A infraestrutura para a nova inteligencia financeira. Agentes de IA que analisam,
              decidem e executam — enquanto voce acompanha tudo em tempo real.
            </p>

            <div className="mt-8 flex items-center justify-center gap-4">
              <a href={HOTMART_URL} target="_blank" rel="noopener noreferrer">
                <Button size="lg" className="gap-2">
                  Comecar agora
                  <ArrowUpRight className="size-4" />
                </Button>
              </a>
              <Link href="#mercados">
                <Button variant="outline" size="lg">
                  Saiba mais
                </Button>
              </Link>
            </div>
          </div>

          {/* Stats bar */}
          <div className="stagger-children mx-auto mt-16 grid max-w-2xl grid-cols-2 gap-6 sm:grid-cols-4">
            {STATS.map((stat) => (
              <div key={stat.label} className="space-y-1">
                <p className="font-mono text-h1 text-foreground sm:text-display">
                  {stat.value}
                </p>
                <p className="text-data text-muted-foreground">{stat.label}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <div className="mx-auto max-w-6xl px-6">
        <div className="divider-gradient" />
      </div>

      {/* ═══ MERCADOS SUPORTADOS ═══ */}
      <section id="mercados" className="mx-auto max-w-6xl px-6 py-20">
        <div className="text-center">
          <p className="text-overline uppercase tracking-wider text-primary">Mercados</p>
          <h2 className="mt-2 text-h1 text-foreground">
            Cobertura completa dos mercados
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-muted-foreground">
            Dados em tempo real e analises de IA para os principais mercados financeiros.
          </p>
        </div>

        <div className="stagger-children mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {MARKETS.map((market) => (
            <div
              key={market.title}
              className="group flex items-start gap-4 rounded-xl border border-border bg-card p-5 transition-all hover:border-border-hover hover:shadow-glow"
            >
              <div className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary/10 transition-colors group-hover:bg-primary/20">
                <market.icon className="size-5 text-primary" />
              </div>
              <div>
                <h3 className="text-base font-semibold text-foreground">{market.title}</h3>
                <p className="mt-1 text-data text-muted-foreground">{market.description}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <div className="mx-auto max-w-6xl px-6">
        <div className="divider-dashed" />
      </div>

      {/* ═══ DIFERENCIAIS ═══ */}
      <section id="features" className="mx-auto max-w-6xl px-6 py-20">
        <div className="text-center">
          <p className="text-overline uppercase tracking-wider text-primary">Diferenciais</p>
          <h2 className="mt-2 text-h1 text-foreground">
            Tudo que voce precisa em uma plataforma
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-muted-foreground">
            Combinamos inteligencia artificial, dados em tempo real e gestao de risco para
            oferecer uma experiencia completa de trading.
          </p>
        </div>

        <div className="stagger-children mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feature) => (
            <div
              key={feature.title}
              className="group rounded-xl border border-border bg-card p-6 transition-all hover:border-border-hover hover:shadow-glow"
            >
              <div className="flex size-10 items-center justify-center rounded-xl bg-primary/10 transition-colors group-hover:bg-primary/20">
                <feature.icon className="size-5 text-primary" />
              </div>
              <h3 className="mt-4 text-base font-semibold text-foreground">{feature.title}</h3>
              <p className="mt-2 text-data text-muted-foreground">{feature.description}</p>
            </div>
          ))}
        </div>
      </section>

      <div className="mx-auto max-w-6xl px-6">
        <div className="divider-gradient" />
      </div>

      {/* ═══ COMO FUNCIONA ═══ */}
      <section className="mx-auto max-w-6xl px-6 py-20">
        <div className="text-center">
          <p className="text-overline uppercase tracking-wider text-primary">Como funciona</p>
          <h2 className="mt-2 text-h1 text-foreground">
            Tres passos para comecar
          </h2>
        </div>

        <div className="stagger-children mt-12 grid gap-8 lg:grid-cols-3">
          {STEPS.map((step) => (
            <div key={step.num} className="relative text-center">
              <div className="mx-auto flex size-14 items-center justify-center rounded-2xl border border-primary/20 bg-primary/10">
                <step.icon className="size-6 text-primary" />
              </div>
              <span className="mt-4 block font-mono text-overline text-primary/60">
                Passo {step.num}
              </span>
              <h3 className="mt-1 text-h3 text-foreground">{step.title}</h3>
              <p className="mt-2 text-data text-muted-foreground">{step.description}</p>
            </div>
          ))}
        </div>
      </section>

      <div className="mx-auto max-w-6xl px-6">
        <div className="divider-dashed" />
      </div>

      {/* ═══ ECOSSISTEMA DE AGENTES ═══ */}
      <section className="mx-auto max-w-6xl px-6 py-20">
        <div className="text-center">
          <p className="text-overline uppercase tracking-wider text-primary">Ecossistema</p>
          <h2 className="mt-2 text-h1 text-foreground">
            Tres agentes, uma estrategia
          </h2>
        </div>

        <div className="stagger-children mt-12 grid gap-6 lg:grid-cols-3">
          <div className="animate-shine-sweep rounded-xl border border-primary/20 bg-card p-6 shadow-glow">
            <div className="flex size-12 items-center justify-center rounded-xl bg-primary/10">
              <Layers className="size-6 text-primary" />
            </div>
            <h3 className="mt-4 text-h3 text-foreground">Trading Agent</h3>
            <p className="mt-2 text-data text-muted-foreground">
              Executa operacoes automaticas baseadas em sinais dos agentes de analise, respeitando
              limites de risco pre-definidos.
            </p>
          </div>

          <div className="animate-shine-sweep rounded-xl border border-info/20 bg-card p-6">
            <div className="flex size-12 items-center justify-center rounded-xl bg-info/10">
              <BarChart3 className="size-6 text-info" />
            </div>
            <h3 className="mt-4 text-h3 text-foreground">Analysis Agent</h3>
            <p className="mt-2 text-data text-muted-foreground">
              Analise tecnica e fundamentalista em tempo real. Identifica padroes, tendencias e
              pontos de entrada/saida.
            </p>
          </div>

          <div className="animate-shine-sweep rounded-xl border border-caution/20 bg-card p-6">
            <div className="flex size-12 items-center justify-center rounded-xl bg-caution/10">
              <Globe className="size-6 text-caution" />
            </div>
            <h3 className="mt-4 text-h3 text-foreground">Risk Agent</h3>
            <p className="mt-2 text-data text-muted-foreground">
              Monitora exposicao, correlacao e drawdown continuamente. Ajusta posicoes
              automaticamente em cenarios de estresse.
            </p>
          </div>
        </div>
      </section>

      <div className="mx-auto max-w-6xl px-6">
        <div className="divider-gradient" />
      </div>

      {/* ═══ KLARIFEED PLACEHOLDER ═══ */}
      <section className="mx-auto max-w-6xl px-6 py-20">
        <div className="text-center">
          <p className="text-overline uppercase tracking-wider text-primary">Klarifeed</p>
          <h2 className="mt-2 text-h1 text-foreground">
            Noticias financeiras por IA
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-muted-foreground">
            Conteudo gerado por inteligencia artificial a partir de fontes oficiais,
            correlacionado com sua carteira de investimentos.
          </p>
        </div>

        <div className="mt-12 flex items-center justify-center">
          <div className="flex items-center gap-3 rounded-xl border border-dashed border-border/50 bg-card/50 px-8 py-6">
            <Newspaper className="size-5 text-muted-foreground/50" />
            <span className="text-data text-muted-foreground/60">
              Noticias em tempo real — em breve nesta pagina
            </span>
          </div>
        </div>
      </section>

      {/* ═══ CTA FINAL ═══ */}
      <section className="relative overflow-hidden border-t border-border">
        <div className="absolute inset-0 texture-scanlines" />
        <div
          className="absolute inset-0 opacity-40"
          style={{ background: "var(--gradient-surface)" }}
        />
        <div className="relative mx-auto max-w-6xl px-6 py-20 text-center">
          <h2 className="text-h1 text-foreground">
            Pronto para comecar?
          </h2>
          <p className="mx-auto mt-3 max-w-md text-muted-foreground">
            Junte-se a plataforma que esta transformando a forma de investir com inteligencia artificial.
          </p>
          <div className="mt-8">
            <a href={HOTMART_URL} target="_blank" rel="noopener noreferrer">
              <Button size="lg" className="gap-2">
                Assinar agora
                <ArrowUpRight className="size-4" />
              </Button>
            </a>
          </div>
        </div>
      </section>

      {/* ═══ FOOTER ═══ */}
      <footer className="border-t border-border bg-card/50">
        <div className="mx-auto max-w-6xl px-6 py-8">
          <div className="flex flex-col items-center gap-6 sm:flex-row sm:justify-between">
            <OpenCapitalLogo
              className="inline-flex items-center gap-2"
              textClassName="text-data font-semibold tracking-tight text-muted-foreground"
              markClassName="size-4 text-muted-foreground"
            />

            <div className="flex items-center gap-6">
              <Link href="/faq" className="text-caption text-muted-foreground transition-colors hover:text-foreground">
                FAQ
              </Link>
              <Link href="/login" className="text-caption text-muted-foreground transition-colors hover:text-foreground">
                Login
              </Link>
              <a
                href={HOTMART_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="text-caption text-muted-foreground transition-colors hover:text-foreground"
              >
                Assinar
              </a>
            </div>

            <span className="font-mono text-caption text-muted-foreground">
              LATENCY &lt;50ms &bull; UPTIME 99.9% &bull; 24/7
            </span>
          </div>
        </div>
      </footer>
    </main>
  );
}
