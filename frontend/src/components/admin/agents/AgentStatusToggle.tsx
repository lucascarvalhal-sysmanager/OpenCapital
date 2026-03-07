import { Button } from "@/components/ui/button";

import type { AgentStatus } from "./types";

type AgentStatusToggleProps = {
  status: AgentStatus;
  disabled?: boolean;
  onToggle: (nextStatus: AgentStatus) => void;
};

export function AgentStatusToggle({ status, disabled, onToggle }: AgentStatusToggleProps) {
  const isActive = status === "active";
  const nextStatus: AgentStatus = isActive ? "inactive" : "active";

  return (
    <Button
      type="button"
      variant="outline"
      size="sm"
      disabled={disabled}
      onClick={() => onToggle(nextStatus)}
      aria-label={isActive ? "Desativar agente" : "Ativar agente"}
    >
      {isActive ? "Desativar" : "Ativar"}
    </Button>
  );
}
