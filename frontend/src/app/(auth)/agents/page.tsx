"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { apiRequest } from "@/lib/api-client";
import type { AgentCatalogEntry, AgentFromAPI } from "@/lib/agent-catalog";
import { mergeWithVisual } from "@/lib/agent-catalog";

type AgentsPayload = {
  agents?: AgentFromAPI[];
};

export default function AgentsCatalogPage() {
  const [agents, setAgents] = useState<AgentCatalogEntry[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const payload = await apiRequest<AgentsPayload>("/api/v1/agents");
        if (cancelled) return;
        const list = (payload.agents ?? []).map(mergeWithVisual);
        setAgents(list);
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Falha ao carregar agentes");
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }

    void load();
    return () => { cancelled = true; };
  }, []);

  return (
    <main className="mx-auto max-w-5xl px-6 py-8">
      <div className="mb-8">
        <h1 className="text-h2 font-semibold">Agentes</h1>
        <p className="mt-1 text-data text-muted-foreground">
          Escolha um agente para comecar sua analise
        </p>
      </div>

      {isLoading && (
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          <Skeleton className="h-56 w-full rounded-xl" />
          <Skeleton className="h-56 w-full rounded-xl" />
          <Skeleton className="h-56 w-full rounded-xl" />
        </div>
      )}

      {!isLoading && error && (
        <p className="text-data text-destructive">{error}</p>
      )}

      {!isLoading && !error && agents.length === 0 && (
        <p className="text-data text-muted-foreground">Nenhum agente disponivel.</p>
      )}

      {!isLoading && !error && agents.length > 0 && (
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {agents.map((agent) => {
            const Icon = agent.Icon;
            const colors = agent.colorClasses;
            return (
              <Link key={agent.slug} href={agent.redirectTo ?? `/agents/${agent.slug}`} className="group">
                <Card className={`h-full border border-border transition-colors group-hover:${colors.border} group-hover:bg-primary/5`}>
                  <CardHeader className="space-y-3 pb-3">
                    <div className="flex items-center gap-3">
                      {agent.slug === "print-and-trade" ? (
                        <img src="/icons/print-and-trade/logo.svg" alt="Print & Trade" className="size-10 object-contain" />
                      ) : (
                        <div className={`flex size-10 items-center justify-center rounded-xl ${colors.bg}`}>
                          <Icon className={`size-5 ${colors.text}`} />
                        </div>
                      )}
                      <CardTitle className="text-base font-semibold">{agent.name}</CardTitle>
                    </div>
                    <p className={`text-data font-semibold ${colors.text}`}>{agent.tagline}</p>
                  </CardHeader>
                  <CardContent className="space-y-3 pt-0">
                    <p className="line-clamp-2 text-caption text-muted-foreground">
                      {agent.description}
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {agent.features.map((feature) => (
                        <Badge key={feature} variant="secondary" className="text-[11px] font-normal">
                          {feature}
                        </Badge>
                      ))}
                    </div>
                    <p className="text-data font-medium text-primary">{agent.ctaText} &rarr;</p>
                  </CardContent>
                </Card>
              </Link>
            );
          })}
        </div>
      )}
    </main>
  );
}
