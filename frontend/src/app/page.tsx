import Link from "next/link";
import { BarChart3, BookOpen, Flame, LineChart, Newspaper, ShieldCheck, Target, Trophy } from "lucide-react";

const ECOSYSTEM_CARDS = [
  {
    title: "News IA",
    subtitle: "Inteligencia de mercado em tempo real",
    bullets: [
      "Top noticias que movem o mercado",
      "Sentimento macro: risco ON ou OFF",
      "Alertas de eventos com volatilidade",
    ],
    action: "Pedir briefing do dia",
    color: "text-sky-700",
    icon: Newspaper,
    href: "/trader/agents/chat?agent=Agente%20de%20Recomendacao%20de%20Investimentos",
  },
  {
    title: "Chart IA",
    subtitle: "Analise tecnica profissional em segundos",
    bullets: [
      "Padroes: IHC, OCO, triangulos, flags",
      "Suportes e resistencias chave",
      "Recomendacao BUY / SELL / NEUTRO",
    ],
    action: "Analisar grafico",
    color: "text-emerald-700",
    icon: LineChart,
    href: "/trader/agents/chat?agent=Agente%20de%20Recomendacao%20de%20Investimentos",
  },
  {
    title: "Closing IA",
    subtitle: "O fechamento que voce precisa ouvir",
    bullets: [
      "Performance do IBOV, dolar e indices",
      "Top ativos que subiram e cairam",
      "Setup de abertura para amanha",
    ],
    action: "Analise do fechamento",
    color: "text-amber-700",
    icon: BarChart3,
    href: "/trader/agents/chat?agent=Agente%20de%20Recomendacao%20de%20Investimentos",
  },
  {
    title: "Portfolio IA",
    subtitle: "Sua carteira sob o microscopio da IA",
    bullets: [
      "Concentracao e diversificacao",
      "Correlacao entre ativos",
      "Sugestoes de rebalanceamento",
    ],
    action: "Analisar minha carteira",
    color: "text-violet-700",
    icon: ShieldCheck,
    href: "/trader/agents/chat?agent=Agente%20de%20Recomendacao%20de%20Investimentos",
  },
  {
    title: "CopyTrade IA",
    subtitle: "Copie com inteligencia, nao no escuro",
    bullets: [
      "Drawdown maximo e consistencia mensal",
      "Win rate vs. resultado liquido",
      "Comparacao entre traders",
    ],
    action: "Analisar meus resultados",
    color: "text-pink-700",
    icon: Target,
    href: "/trader/agents/chat?agent=Agente%20de%20Recomendacao%20de%20Investimentos",
  },
  {
    title: "SURIA",
    subtitle: "Sua assessora financeira pessoal 24/7",
    bullets: [
      "Orcamento e reserva de emergencia",
      "Planejamento de aportes mensais",
      "Simulacoes de metas financeiras",
    ],
    action: "Cuidar da minha financa",
    color: "text-yellow-700",
    icon: BookOpen,
    href: "/trader/agents/chat?agent=Agente%20de%20Recomendacao%20de%20Investimentos",
  },
];

const MISSION_ITEMS = [
  { label: "Usar uma IA hoje", xp: "+50 XP" },
  { label: "Ver aula na Capital School", xp: "+80 XP" },
  { label: "Analisar grafico com Chart IA", xp: "+60 XP" },
  { label: "Verificar Closing IA", xp: "+40 XP" },
];

export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-background via-background to-muted/40">
      <div className="container mx-auto px-4 py-6 lg:px-8">
        <header className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-card/80 p-3 backdrop-blur">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/20 font-bold text-primary">
              AI
            </div>
            <div>
              <p className="text-sm font-semibold text-foreground">FinanceAI</p>
              <p className="text-xs uppercase tracking-[0.14em] text-muted-foreground">Area do Aluno</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Link href="/trader/history" className="rounded-xl border border-border bg-background px-3 py-1.5 text-xs font-medium text-foreground hover:bg-accent">
              Historico
            </Link>
            <Link href="/trader/agents" className="rounded-xl border border-border bg-background px-3 py-1.5 text-xs font-medium text-foreground hover:bg-accent">
              Agentes
            </Link>
            <Link href="/trader/agents/live" className="rounded-xl border border-border bg-background px-3 py-1.5 text-xs font-medium text-foreground hover:bg-accent">
              Tempo real
            </Link>
            <Link href="/trader/agents/chat?agent=Agente%20de%20Recomendacao%20de%20Investimentos" className="rounded-xl bg-primary px-3 py-1.5 text-xs font-semibold text-primary-foreground">
              Conversar com IA
            </Link>
          </div>
        </header>

        <section className="mb-6 rounded-2xl border border-border bg-card p-5 shadow-sm">
          <p className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Bem-vindo de volta</p>
          <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-2xl font-semibold text-foreground">Suriel Ports</h1>
              <p className="mt-1 text-sm text-muted-foreground">
                <span className="font-medium text-emerald-700">Online</span> · Plano Pro ·{" "}
                <span className="text-orange-600">7 dias de sequencia</span>
              </p>
            </div>
            <div className="rounded-xl border border-border bg-accent px-4 py-2 text-xs text-accent-foreground">
              8 ferramentas de IA disponiveis
            </div>
          </div>
        </section>

        <div className="grid gap-5 lg:grid-cols-[1fr_320px]">
          <section>
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">Ecossistema de IAs</h2>
              <span className="text-xs text-muted-foreground">Integrado com agentes do time de IA</span>
            </div>
            <div className="grid gap-4 md:grid-cols-2">
              {ECOSYSTEM_CARDS.map((card) => {
                const Icon = card.icon;
                return (
                  <article
                    key={card.title}
                    className="rounded-2xl border border-border bg-card p-4 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
                  >
                    <div className="mb-3 flex items-center justify-between">
                      <div className={`flex h-9 w-9 items-center justify-center rounded-xl bg-accent ${card.color}`}>
                        <Icon size={18} />
                      </div>
                      <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-200">
                        ativo
                      </span>
                    </div>
                    <h3 className="text-lg font-semibold text-card-foreground">{card.title}</h3>
                    <p className={`mt-1 text-sm font-medium ${card.color}`}>{card.subtitle}</p>
                    <ul className="mt-3 space-y-2 text-xs text-muted-foreground">
                      {card.bullets.map((bullet) => (
                        <li key={bullet} className="flex items-start gap-2">
                          <span className="mt-1 h-1.5 w-1.5 rounded-full bg-primary/70" />
                          <span>{bullet}</span>
                        </li>
                      ))}
                    </ul>
                    <Link
                      href={card.href}
                      className={`mt-4 inline-flex items-center text-sm font-semibold ${card.color}`}
                    >
                      {card.action} <span className="ml-1">›</span>
                    </Link>
                  </article>
                );
              })}
            </div>

            <section className="mt-5 rounded-2xl border border-border bg-card p-4 shadow-sm">
              <h3 className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">Educacao</h3>
              <div className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-accent/50 px-4 py-3">
                <div>
                  <p className="text-sm font-semibold text-card-foreground">Capital School <span className="ml-1 rounded bg-rose-100 px-1.5 py-0.5 text-[10px] font-bold text-rose-700 dark:bg-rose-900/30 dark:text-rose-200">ao vivo</span></p>
                  <p className="text-xs text-muted-foreground">
                    Aulas ao vivo da semana, analises de mercado, gravacoes e grade de horarios.
                  </p>
                </div>
                <Link href="/trader/agents" className="rounded-lg border border-border bg-background px-3 py-1.5 text-xs font-semibold text-foreground hover:bg-accent">
                  Ver conteudo
                </Link>
              </div>
            </section>
          </section>

          <aside className="space-y-4">
            <section className="rounded-2xl border border-border bg-card p-4 shadow-sm">
              <div className="mb-2 flex items-center justify-between">
                <p className="text-xs font-semibold uppercase tracking-[0.16em] text-muted-foreground">Sua jornada</p>
                <Trophy size={16} className="text-primary" />
              </div>
              <div className="rounded-xl border border-border bg-accent/50 p-3">
                <p className="text-xs text-muted-foreground">Rank atual</p>
                <p className="text-3xl font-bold text-card-foreground">1.240</p>
                <p className="text-xs font-semibold text-[#7b65e8]">Trader</p>
                <div className="mt-3 h-2 rounded bg-secondary">
                  <div className="h-2 w-[62%] rounded bg-primary" />
                </div>
              </div>
            </section>

            <section className="rounded-2xl border border-orange-200 bg-gradient-to-br from-orange-50 to-amber-100 p-4 shadow-sm dark:border-orange-900/40 dark:from-orange-950/30 dark:to-amber-950/30">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold uppercase tracking-[0.16em] text-orange-700 dark:text-orange-300">Sequencia ativa</p>
                <Flame size={18} className="text-orange-500" />
              </div>
              <p className="mt-2 text-3xl font-bold text-foreground">7 dias</p>
              <p className="text-xs text-orange-700 dark:text-orange-300">Continue hoje para chegar a 8.</p>
              <div className="mt-3 flex gap-1.5">
                {["S", "T", "Q", "Q", "S", "S", "D"].map((day, idx) => (
                  <div key={`${day}-${idx}`} className="flex h-7 w-7 items-center justify-center rounded-full bg-orange-500 text-[10px] font-bold text-white">
                    {day}
                  </div>
                ))}
              </div>
            </section>

            <section className="rounded-2xl border border-border bg-card p-4 shadow-sm">
              <p className="mb-3 text-xs font-semibold uppercase tracking-[0.16em] text-muted-foreground">Missoes do dia</p>
              <div className="space-y-2">
                {MISSION_ITEMS.map((mission) => (
                  <div key={mission.label} className="flex items-center justify-between rounded-lg border border-border bg-background px-3 py-2">
                    <p className="text-xs text-foreground">{mission.label}</p>
                    <span className="text-xs font-semibold text-emerald-700">{mission.xp}</span>
                  </div>
                ))}
              </div>
            </section>
          </aside>
        </div>
      </div>
    </div>
  );
}
