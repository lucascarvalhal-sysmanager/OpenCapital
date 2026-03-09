"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { AlertCircle, ArrowLeft } from "lucide-react";
import Link from "next/link";

import { AgentFlowLayout } from "@/components/agents/pages/AgentFlowLayout";
import { Skeleton } from "@/components/ui/skeleton";
import { apiRequest } from "@/lib/api-client";
import type { AgentCatalogEntry, AgentFromAPI } from "@/lib/agent-catalog";
import { mergeWithVisual } from "@/lib/agent-catalog";

type AgentDetailPayload = {
  agent?: AgentFromAPI;
};

export default function AgentSlugPage() {
  const params = useParams<{ slug: string }>();
  const slug = params?.slug ?? "";
  const [agent, setAgent] = useState<AgentCatalogEntry | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!slug) {
      setIsLoading(false);
      return;
    }

    let cancelled = false;

    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const payload = await apiRequest<AgentDetailPayload>(`/api/v1/agents/${slug}`);
        if (cancelled) return;
        if (payload.agent) {
          setAgent(mergeWithVisual(payload.agent));
        } else {
          setAgent(null);
        }
      } catch (err) {
        if (cancelled) return;
        const message = err instanceof Error ? err.message : "Falha ao carregar agente";
        if (message.toLowerCase().includes("nao encontrado")) {
          setAgent(null);
        } else {
          setError(message);
        }
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }

    void load();
    return () => { cancelled = true; };
  }, [slug]);

  if (isLoading) {
    return (
      <main className="mx-auto max-w-4xl px-6 py-8">
        <Skeleton className="mb-6 h-8 w-20" />
        <div className="space-y-4">
          <div className="flex items-center gap-4">
            <Skeleton className="size-12 rounded-xl" />
            <div className="space-y-2">
              <Skeleton className="h-6 w-48" />
              <Skeleton className="h-4 w-72" />
            </div>
          </div>
          <Skeleton className="h-64 w-full rounded-xl" />
        </div>
      </main>
    );
  }

  if (error) {
    return (
      <main className="mx-auto max-w-4xl px-6 py-16">
        <div className="flex flex-col items-center justify-center">
          <div className="mb-4 flex size-14 items-center justify-center rounded-2xl bg-destructive/10">
            <AlertCircle className="size-7 text-destructive" />
          </div>
          <h1 className="text-h3 font-semibold">Erro ao carregar agente</h1>
          <p className="mt-2 text-data text-muted-foreground">{error}</p>
          <Link
            href="/agents"
            className="mt-6 inline-flex items-center gap-2 rounded-lg border border-border bg-background px-4 py-2 text-sm font-medium hover:bg-muted"
          >
            <ArrowLeft className="size-4" />
            Voltar ao catalogo
          </Link>
        </div>
      </main>
    );
  }

  if (!agent) {
    return (
      <main className="mx-auto max-w-4xl px-6 py-16">
        <div className="flex flex-col items-center justify-center">
          <div className="mb-4 flex size-14 items-center justify-center rounded-2xl bg-destructive/10">
            <AlertCircle className="size-7 text-destructive" />
          </div>
          <h1 className="text-h3 font-semibold">Agente nao encontrado</h1>
          <p className="mt-2 text-data text-muted-foreground">
            O agente &quot;{slug}&quot; nao esta disponivel.
          </p>
          <Link
            href="/agents"
            className="mt-6 inline-flex items-center gap-2 rounded-lg border border-border bg-background px-4 py-2 text-sm font-medium hover:bg-muted"
          >
            <ArrowLeft className="size-4" />
            Voltar ao catalogo
          </Link>
        </div>
      </main>
    );
  }

  return (
    <main className="h-screen overflow-auto">
      <div className="mb-4 px-6 pt-4">
        <Link
          href="/agents"
          className="inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-sm text-muted-foreground hover:bg-muted hover:text-foreground"
        >
          <ArrowLeft className="size-4" />
          Agentes
        </Link>
      </div>
      <AgentFlowLayout agent={agent} />
    </main>
  );
}
