import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { resolveColorClasses, resolveIcon } from "@/lib/agent-icons";

import { AgentDeleteDialog } from "./AgentDeleteDialog";
import type { AdminAgent } from "./types";

type AgentRegistryTableProps = {
  agents: AdminAgent[];
  isSaving?: boolean;
  onEdit: (agent: AdminAgent) => void;
  onDelete: (agent: AdminAgent) => Promise<void> | void;
};

export function AgentRegistryTable({
  agents,
  isSaving,
  onEdit,
  onDelete,
}: AgentRegistryTableProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Agentes cadastrados</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {agents.length === 0 ? (
          <p className="text-data text-muted-foreground">Nenhum agente cadastrado.</p>
        ) : null}

        {agents.map((agent) => {
          const Icon = resolveIcon(agent.icon);
          const colors = resolveColorClasses(agent.color);
          return (
          <div key={agent.id} className="rounded-md border p-3">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  {agent.icon === "print-and-trade" ? (
                    <img src="/icons/print-and-trade/logo.svg" alt="Print & Trade" className="size-7 object-contain" />
                  ) : (
                    <div className={`flex size-7 shrink-0 items-center justify-center rounded-lg ${colors.bg}`}>
                      <Icon className={`size-4 ${colors.text}`} />
                    </div>
                  )}
                  <p className={`text-data font-medium ${colors.text}`}>{agent.name}</p>
                </div>
                <p className="mt-0.5 text-caption text-muted-foreground">{agent.tagline}</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  <Badge variant={agent.status === "active" ? "default" : "secondary"}>
                    {agent.status === "active" ? "Ativo" : "Inativo"}
                  </Badge>
                  <Badge variant={agent.available ? "default" : "outline"}>
                    {agent.available ? "Disponivel" : "Indisponivel"}
                  </Badge>
                  <Badge variant="outline">{agent.slug}</Badge>
                  {agent.updatedAt ? (
                    <span className="text-caption text-muted-foreground">
                      Atualizado: {new Date(agent.updatedAt).toLocaleDateString("pt-BR")}
                    </span>
                  ) : null}
                </div>
              </div>
              <div className="flex gap-2">
                <Button type="button" variant="outline" size="sm" disabled={isSaving} onClick={() => onEdit(agent)}>
                  Editar
                </Button>
                <AgentDeleteDialog agentName={agent.name} disabled={isSaving} onConfirm={() => onDelete(agent)} />
              </div>
            </div>
          </div>
          );
        })}
      </CardContent>
    </Card>
  );
}
