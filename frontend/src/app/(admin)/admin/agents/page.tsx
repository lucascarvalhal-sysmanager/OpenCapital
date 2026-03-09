"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ArrowLeft, Plus } from "lucide-react";

import { AgentFormDialog } from "@/components/admin/agents/AgentFormDialog";
import { AgentRegistryTable } from "@/components/admin/agents/AgentRegistryTable";
import type { AdminAgent } from "@/components/admin/agents/types";
import { Button } from "@/components/ui/button";
import { apiRequest } from "@/lib/api-client";

type AgentsResponse = {
  agents?: AdminAgent[];
};

type AgentFormData = {
  name: string;
  slug: string;
  tagline: string;
  description: string;
  features: string;
  ctaText: string;
  icon: string;
  color: string;
  status: "active" | "inactive";
  runtimeEndpoint: string;
};

export default function AdminAgentsPage() {
  const [agents, setAgents] = useState<AdminAgent[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingAgent, setEditingAgent] = useState<AdminAgent | null>(null);

  const formMode = editingAgent ? "edit" : "create";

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

  async function handleSubmit(formData: AgentFormData) {
    setIsSaving(true);
    setError(null);

    const features = formData.features
      .split(",")
      .map((f) => f.trim())
      .filter(Boolean);

    const body = {
      name: formData.name.trim(),
      slug: formData.slug.trim(),
      tagline: formData.tagline.trim(),
      description: formData.description.trim(),
      features,
      ctaText: formData.ctaText.trim() || "Iniciar conversa",
      icon: formData.icon || "bot",
      color: formData.color || "primary",
      status: formData.status,
      runtimeEndpoint: formData.runtimeEndpoint.trim(),
    };

    try {
      if (editingAgent) {
        await apiRequest(`/api/v1/admin/agents/${editingAgent.id}`, {
          method: "PATCH",
          body,
        });
      } else {
        await apiRequest("/api/v1/admin/agents", {
          method: "POST",
          body,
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
        <h1 className="text-h1 tracking-tight">Registro de Agentes</h1>
        <p className="text-data text-muted-foreground">
          Gerencie os agentes da plataforma. Cadastre nome, slug, descricao e endpoint de runtime.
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
          isSaving={isSaving}
          onEdit={(agent) => {
            setEditingAgent(agent);
            setIsFormOpen(true);
          }}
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
        onSubmit={handleSubmit}
      />
    </main>
  );
}
