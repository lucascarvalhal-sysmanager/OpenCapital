"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { getAgentsRegistry } from "@/lib/agents";

export function AgentRegistry() {
  const query = useQuery({
    queryKey: ["agents-registry"],
    queryFn: getAgentsRegistry,
  });

  if (query.isLoading) {
    return (
      <section className="rounded-lg border border-border bg-card p-4">
        <h1 className="text-xl font-semibold">Ecossistema de Agentes</h1>
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          <Skeleton className="h-36 w-full" />
          <Skeleton className="h-36 w-full" />
        </div>
      </section>
    );
  }

  if (query.isError || !query.data) {
    return (
      <section className="rounded-lg border border-border bg-card p-4">
        <h1 className="text-xl font-semibold">Ecossistema de Agentes</h1>
        <p role="alert" className="mt-3 text-sm text-destructive">
          Nao foi possivel carregar os agentes.
        </p>
      </section>
    );
  }

  return (
    <section className="rounded-lg border border-border bg-card p-4">
      <h1 className="text-xl font-semibold">Ecossistema de Agentes</h1>
      <p className="mt-1 text-sm text-muted-foreground">
        Selecione um agente para iniciar analises e operacoes assistidas.
      </p>

      <div className="mt-4 grid gap-3 md:grid-cols-2">
        {query.data.items.map((agent) => {
          const inactive = agent.status !== "active";
          return (
            <article
              key={agent.id}
              role="article"
              aria-label={agent.name}
              className={`rounded border p-4 ${inactive ? "border-dashed opacity-70" : "border-border"}`}
            >
              <div className="mb-2 flex items-center justify-between gap-2">
                <h2 className="text-base font-semibold">{agent.name}</h2>
                <span className="text-xs text-muted-foreground">
                  {inactive ? "Inativo" : "Ativo"}
                </span>
              </div>

              <p className="mb-3 text-sm text-muted-foreground">{agent.description}</p>
              <p className="mb-3 text-xs text-muted-foreground">
                Mercados: {agent.markets.join(", ")}
              </p>

              {inactive ? (
                <Button type="button" size="sm" variant="outline" disabled aria-disabled="true">
                  Em breve
                </Button>
              ) : (
                <Button asChild size="sm">
                  <Link href={`/trader/agents/chat?agent=${encodeURIComponent(agent.name)}`}>
                    {agent.actionLabel}
                  </Link>
                </Button>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}
