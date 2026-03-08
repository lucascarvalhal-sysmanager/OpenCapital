import { useMemo } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

import { AgentDeleteDialog } from "./AgentDeleteDialog";
import { AgentStatusToggle } from "./AgentStatusToggle";
import type { AdminAgent, AgentStatus } from "./types";

type AgentRegistryTableProps = {
  agents: AdminAgent[];
  search: string;
  filterType: string;
  isSaving?: boolean;
  onSearchChange: (value: string) => void;
  onFilterTypeChange: (value: string) => void;
  onEdit: (agent: AdminAgent) => void;
  onToggleStatus: (agent: AdminAgent, status: AgentStatus) => Promise<void> | void;
  onDelete: (agent: AdminAgent) => Promise<void> | void;
};

export function AgentRegistryTable({
  agents,
  search,
  filterType,
  isSaving,
  onSearchChange,
  onFilterTypeChange,
  onEdit,
  onToggleStatus,
  onDelete,
}: AgentRegistryTableProps) {
  const agentTypes = useMemo(() => {
    const values = new Set<string>();
    for (const item of agents) {
      const normalized = item.type.trim();
      if (normalized) values.add(normalized);
    }
    return Array.from(values).sort();
  }, [agents]);

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    return agents.filter((item) => {
      if (filterType && item.type !== filterType) return false;
      if (!term) return true;
      return (
        item.name.toLowerCase().includes(term) ||
        item.description.toLowerCase().includes(term) ||
        item.type.toLowerCase().includes(term)
      );
    });
  }, [agents, filterType, search]);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Agentes cadastrados</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="grid gap-2 md:grid-cols-2">
          <Input placeholder="Buscar por nome, tipo ou descricao" value={search} onChange={(e) => onSearchChange(e.target.value)} />
          <select
            className="h-9 rounded-md border border-input bg-background px-3 text-data"
            value={filterType}
            onChange={(e) => onFilterTypeChange(e.target.value)}
          >
            <option value="">Todos os tipos</option>
            {agentTypes.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>

        {filtered.length === 0 ? <p className="text-data text-muted-foreground">Nenhum agente encontrado.</p> : null}

        {filtered.map((agent) => (
          <div key={agent.id} className="rounded-md border p-3">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <p className="text-data font-medium">{agent.name}</p>
                <p className="text-caption text-muted-foreground">{agent.description}</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  <Badge variant="secondary">{agent.type || "sem-tipo"}</Badge>
                  {agent.markets.map((market) => (
                    <Badge key={`${agent.id}-${market}`} variant="outline">
                      {market}
                    </Badge>
                  ))}
                  <Badge variant="outline">{agent.status}</Badge>
                </div>
              </div>

              <div className="flex flex-wrap justify-end gap-2">
                <Button type="button" variant="outline" size="sm" disabled={isSaving} onClick={() => onEdit(agent)}>
                  Editar
                </Button>
                <AgentStatusToggle
                  status={agent.status}
                  disabled={isSaving}
                  onToggle={(status) => onToggleStatus(agent, status)}
                />
                <AgentDeleteDialog
                  agentName={agent.name}
                  disabled={isSaving}
                  onConfirm={() => onDelete(agent)}
                />
              </div>
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
