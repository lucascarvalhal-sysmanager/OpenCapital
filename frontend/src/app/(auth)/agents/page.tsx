"use client";

import { useEffect, useMemo, useState } from "react";

import { AgentCard } from "@/components/agents/AgentCard";
import { AgentFilters } from "@/components/agents/AgentFilters";
import type { AgentFiltersValue, AgentSummary } from "@/components/agents/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { apiRequest } from "@/lib/api-client";

const DEFAULT_FILTERS: AgentFiltersValue = {
  market: "all",
  type: "",
};

type AgentsPayload = {
  agents?: AgentSummary[];
};

function buildQuery(filters: AgentFiltersValue): string {
  const params = new URLSearchParams();
  if (filters.market !== "all") {
    params.set("market", filters.market);
  }
  if (filters.type.trim()) {
    params.set("type", filters.type.trim());
  }
  const query = params.toString();
  return query ? `?${query}` : "";
}

export default function AgentsListPage() {
  const [filters, setFilters] = useState<AgentFiltersValue>(DEFAULT_FILTERS);
  const [agents, setAgents] = useState<AgentSummary[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const query = useMemo(() => buildQuery(filters), [filters]);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const payload = await apiRequest<AgentsPayload>(`/api/v1/agents${query}`);
        if (cancelled) return;
        setAgents(payload.agents ?? []);
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Falha ao carregar agentes");
        setAgents([]);
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }

    void load();

    return () => {
      cancelled = true;
    };
  }, [query]);

  return (
    <main className="min-h-screen">
      <div className="mx-auto max-w-6xl space-y-4 p-6">
        <header className="space-y-1">
          <h1 className="text-2xl font-bold">Registry de Agentes</h1>
          <p className="text-sm text-muted-foreground">Explore os agentes disponiveis para o seu perfil.</p>
        </header>

        <AgentFilters value={filters} onChange={setFilters} />

        {isLoading ? (
          <div className="grid gap-3 md:grid-cols-2">
            <Skeleton className="h-40 w-full" />
            <Skeleton className="h-40 w-full" />
          </div>
        ) : null}

        {!isLoading && error ? (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Erro ao carregar agentes</CardTitle>
            </CardHeader>
            <CardContent className="text-sm text-loss">{error}</CardContent>
          </Card>
        ) : null}

        {!isLoading && !error && agents.length === 0 ? (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Nenhum agente encontrado</CardTitle>
            </CardHeader>
            <CardContent className="text-sm text-muted-foreground">
              Ajuste os filtros para tentar novamente.
            </CardContent>
          </Card>
        ) : null}

        {!isLoading && !error && agents.length > 0 ? (
          <div className="grid gap-3 md:grid-cols-2">
            {agents.map((agent) => (
              <AgentCard key={agent.id} agent={agent} href={`/agents/${agent.id}`} />
            ))}
          </div>
        ) : null}
      </div>
    </main>
  );
}
