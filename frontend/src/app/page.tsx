import {
  ArrowUpRight,
  BarChart3,
  Brain,
  Globe,
  Layers,
  Shield,
  Target,
  TrendingUp,
  Zap,
} from "lucide-react";
import Link from "next/link";

import { OpenCapitalLogo } from "@/components/brand/open-capital-logo";
import { Button } from "@/components/ui/button";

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

const STATS = [
  { value: "99.9%", label: "Uptime" },
  { value: "<50ms", label: "Latencia" },
  { value: "24/7", label: "Operacao" },
  { value: "3", label: "Agentes IA" },
];

export default function HomePage() {
  return (
    <main className="min-h-screen bg-background">
      {/* Nav */}
      <nav className="sticky top-0 z-[200] border-b border-border bg-background/80 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-6">
          <OpenCapitalLogo
            className="inline-flex items-center gap-2"
            textClassName="text-base font-semibold tracking-tight text-foreground"
            markClassName="size-5 text-signal-green"
          />
          <div className="flex items-center gap-3">
            <Link href="/login">
              <Button variant="ghost" size="sm">Entrar</Button>
            </Link>
            <Link href="/login">
              <Button size="sm">Comecar agora</Button>
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero */}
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
              <Link href="/login">
                <Button size="lg" className="gap-2">
                  Acessar plataforma
                  <ArrowUpRight className="size-4" />
                </Button>
              </Link>
              <Link href="#features">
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
                <p className="font-mono text-2xl font-bold text-foreground sm:text-3xl">
                  {stat.value}
                </p>
                <p className="text-sm text-muted-foreground">{stat.label}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <div className="mx-auto max-w-6xl px-6">
        <div className="divider-gradient" />
      </div>

      {/* Features */}
      <section id="features" className="mx-auto max-w-6xl px-6 py-20">
        <div className="text-center">
          <p className="text-overline uppercase tracking-wider text-primary">Funcionalidades</p>
          <h2 className="mt-2 text-h1 font-bold text-foreground">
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
              <p className="mt-2 text-sm text-muted-foreground">{feature.description}</p>
            </div>
          ))}
        </div>
      </section>

      <div className="mx-auto max-w-6xl px-6">
        <div className="divider-dashed" />
      </div>

      {/* Ecosystem */}
      <section className="mx-auto max-w-6xl px-6 py-20">
        <div className="text-center">
          <p className="text-overline uppercase tracking-wider text-primary">Ecossistema</p>
          <h2 className="mt-2 text-h1 font-bold text-foreground">
            Tres agentes, uma estrategia
          </h2>
        </div>

        <div className="stagger-children mt-12 grid gap-6 lg:grid-cols-3">
          <div className="animate-shine-sweep rounded-xl border border-primary/20 bg-card p-6 shadow-glow">
            <div className="flex size-12 items-center justify-center rounded-xl bg-primary/10">
              <Layers className="size-6 text-primary" />
            </div>
            <h3 className="mt-4 text-lg font-semibold text-foreground">Trading Agent</h3>
            <p className="mt-2 text-sm text-muted-foreground">
              Executa operacoes automaticas baseadas em sinais dos agentes de analise, respeitando
              limites de risco pre-definidos.
            </p>
          </div>

          <div className="animate-shine-sweep rounded-xl border border-info/20 bg-card p-6">
            <div className="flex size-12 items-center justify-center rounded-xl bg-info/10">
              <BarChart3 className="size-6 text-info" />
            </div>
            <h3 className="mt-4 text-lg font-semibold text-foreground">Analysis Agent</h3>
            <p className="mt-2 text-sm text-muted-foreground">
              Analise tecnica e fundamentalista em tempo real. Identifica padroes, tendencias e
              pontos de entrada/saida.
            </p>
          </div>

          <div className="animate-shine-sweep rounded-xl border border-caution/20 bg-card p-6">
            <div className="flex size-12 items-center justify-center rounded-xl bg-caution/10">
              <Globe className="size-6 text-caution" />
            </div>
            <h3 className="mt-4 text-lg font-semibold text-foreground">Risk Agent</h3>
            <p className="mt-2 text-sm text-muted-foreground">
              Monitora exposicao, correlacao e drawdown continuamente. Ajusta posicoes
              automaticamente em cenarios de estresse.
            </p>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="relative overflow-hidden border-t border-border">
        <div className="absolute inset-0 texture-scanlines" />
        <div
          className="absolute inset-0 opacity-40"
          style={{ background: "var(--gradient-surface)" }}
        />
        <div className="relative mx-auto max-w-6xl px-6 py-20 text-center">
          <h2 className="text-h1 font-bold text-foreground">
            Pronto para comecar?
          </h2>
          <p className="mx-auto mt-3 max-w-md text-muted-foreground">
            Acesse a plataforma e deixe a inteligencia artificial trabalhar por voce.
          </p>
          <div className="mt-8">
            <Link href="/login">
              <Button size="lg" className="gap-2">
                Acessar plataforma
                <ArrowUpRight className="size-4" />
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border bg-card/50">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
          <OpenCapitalLogo
            className="inline-flex items-center gap-2"
            textClassName="text-sm font-semibold tracking-tight text-muted-foreground"
            markClassName="size-4 text-muted-foreground"
          />
          <span className="font-mono text-caption text-muted-foreground">
            LATENCY &lt;50ms &bull; UPTIME 99.9% &bull; 24/7
          </span>
        </div>
      </footer>
    </main>
  );
}
