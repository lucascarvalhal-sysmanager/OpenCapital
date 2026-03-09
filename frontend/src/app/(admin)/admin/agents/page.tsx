"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowLeft, Plus } from "lucide-react";

import { AgentFormDialog } from "@/components/admin/agents/AgentFormDialog";
import { AgentRegistryTable } from "@/components/admin/agents/AgentRegistryTable";
import type { AdminAgent, AdminAgentPayload, AgentStatus } from "@/components/admin/agents/types";
import { Button } from "@/components/ui/button";
import { apiRequest } from "@/lib/api-client";

type AgentsResponse = {
  agents?: AdminAgent[];
};

export default function AdminAgentsPage() {
  const [agents, setAgents] = useState<AdminAgent[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [filterType, setFilterType] = useState("");
  const [filterInteractionMode, setFilterInteractionMode] = useState("");

  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingAgent, setEditingAgent] = useState<AdminAgent | null>(null);

  const formMode = useMemo(() => (editingAgent ? "edit" : "create"), [editingAgent]);

  const loadAgents = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await apiRequest<AgentsResponse>("/api/v1/admin/agents");
      setAgents(data.agents ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar agentes");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAgents();
  }, [loadAgents]);

  async function handleCreateOrUpdate(payload: AdminAgentPayload) {
    setIsSaving(true);
    setError(null);
    try {
      if (editingAgent) {
        await apiRequest(`/api/v1/admin/agents/${editingAgent.id}`, {
          method: "PATCH",
          body: payload,
        });
      } else {
        await apiRequest("/api/v1/admin/agents", {
          method: "POST",
          body: payload,
        });
      }
      setIsFormOpen(false);
      setEditingAgent(null);
      await loadAgents();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar agente");
    } finally {
      setIsSaving(false);
    }
  }

  async function handleToggleStatus(agent: AdminAgent, nextStatus: AgentStatus) {
    setEditingAgent(agent);
    await handleCreateOrUpdate({
      name: agent.name ?? "",
      description: agent.description ?? "",
      type: agent.type ?? "",
      markets: agent.markets ?? ["B3"],
      status: nextStatus,
      runtimeEndpoint: agent.runtimeEndpoint ?? "",
      appName: agent.appName ?? null,
      interactionMode: agent.interactionMode ?? "conversation",
      transportMode: agent.transportMode ?? "request_response",
      resultMode: agent.resultMode ?? "markdown",
      rendererKey: agent.rendererKey ?? null,
      supportsSession: agent.supportsSession ?? true,
      inputSchema: agent.inputSchema ?? null,
      config: agent.config ?? {},
    });
  }

  async function handleDelete(agent: AdminAgent) {
    setIsSaving(true);
    setError(null);
    try {
      await apiRequest(`/api/v1/admin/agents/${agent.id}`, {
        method: "DELETE",
      });
      await loadAgents();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao remover agente");
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <main className="mx-auto max-w-7xl space-y-6 p-6">
      <div className="space-y-2">
        <Link
          href="/admin"
          className="inline-flex items-center gap-1 text-data text-muted-foreground transition-colors hover:text-foreground"
        >
          <ArrowLeft className="size-4" /> Voltar para admin
        </Link>
        <h1 className="text-h1 tracking-tight">Admin de Agentes</h1>
        <p className="text-data text-muted-foreground">
          Gerencie o registry de agentes de IA que sera exibido aos traders.
        </p>
      </div>

      {error ? <p className="text-data text-destructive">{error}</p> : null}

      <div>
        <Button
          type="button"
          onClick={() => {
            setEditingAgent(null);
            setIsFormOpen(true);
          }}
        >
          <Plus className="size-4" /> Novo agente
        </Button>
      </div>

      {isLoading ? <p className="text-data text-muted-foreground">Carregando agentes...</p> : null}

      {!isLoading ? (
        <AgentRegistryTable
          agents={agents}
          search={search}
          filterType={filterType}
          filterInteractionMode={filterInteractionMode}
          isSaving={isSaving}
          onSearchChange={setSearch}
          onFilterTypeChange={setFilterType}
          onFilterInteractionModeChange={setFilterInteractionMode}
          onEdit={(agent) => {
            setEditingAgent(agent);
            setIsFormOpen(true);
          }}
          onToggleStatus={(agent, status) => handleToggleStatus(agent, status)}
          onDelete={(agent) => handleDelete(agent)}
        />
      ) : null}

      <AgentFormDialog
        open={isFormOpen}
        mode={formMode}
        initialAgent={editingAgent}
        isSaving={isSaving}
        onClose={() => {
          setIsFormOpen(false);
          setEditingAgent(null);
        }}
        onSubmit={handleCreateOrUpdate}
      />
    </main>
  );
}
