import { Badge } from "@/components/ui/badge";

type AgentStatusToggleProps = {
  status: "active" | "inactive";
};

export function AgentStatusToggle({ status }: AgentStatusToggleProps) {
  return (
    <Badge variant={status === "active" ? "default" : "secondary"}>
      {status === "active" ? "Ativo" : "Inativo"}
    </Badge>
  );
}
