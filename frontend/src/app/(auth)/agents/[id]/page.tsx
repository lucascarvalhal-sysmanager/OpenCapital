"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";

import { AgentPage } from "@/components/agents/AgentPage";
import type { AgentDetail } from "@/components/agents/types";
import { ApiError, apiRequest } from "@/lib/api-client";

type AgentDetailPayload = {
  agent?: AgentDetail;
};

export default function AgentDetailRoute() {
  const params = useParams<{ id: string }>();
  const agentId = params?.id ?? "";
  const [agent, setAgent] = useState<AgentDetail | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [isEngineUnavailable, setIsEngineUnavailable] = useState<boolean>(false);
  const [isCheckingEngine, setIsCheckingEngine] = useState<boolean>(false);

  async function checkAgentEngine(id: string) {
    if (!id) return;
    setIsCheckingEngine(true);
    try {
      await apiRequest(`/api/v1/agents/${id}/invoke`, {
        method: "POST",
        body: { input: "ping" },
      });
      setIsEngineUnavailable(false);
    } catch (err) {
      if (err instanceof ApiError && err.status === 503) {
        setIsEngineUnavailable(true);
      } else {
        setIsEngineUnavailable(false);
      }
    } finally {
      setIsCheckingEngine(false);
    }
  }

  useEffect(() => {
    if (!agentId) {
      setAgent(null);
      setIsLoading(false);
      return;
    }

    let cancelled = false;

    async function load() {
      setIsLoading(true);
      setError(null);
      setIsEngineUnavailable(false);
      try {
        const payload = await apiRequest<AgentDetailPayload>(`/api/v1/agents/${agentId}`);
        if (cancelled) return;
        setAgent(payload.agent ?? null);
        await checkAgentEngine(agentId);
      } catch (err) {
        if (cancelled) return;
        const message = err instanceof Error ? err.message : "Falha ao carregar agente";
        if (message.toLowerCase().includes("nao encontrado")) {
          setAgent(null);
          setError(null);
        } else {
          setError(message);
        }
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }

    void load();

    return () => {
      cancelled = true;
    };
  }, [agentId]);

  return (
    <main className="min-h-screen">
      <div className="mx-auto max-w-4xl p-6">
        <AgentPage
          agent={agent}
          isLoading={isLoading}
          error={error}
          isEngineUnavailable={isEngineUnavailable}
          isCheckingEngine={isCheckingEngine}
          onRetryEngineCheck={() => {
            void checkAgentEngine(agentId);
          }}
        />
      </div>
    </main>
  );
}
