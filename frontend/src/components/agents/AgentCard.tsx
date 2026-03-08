import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

import type { AgentSummary } from "./types";

type AgentCardProps = {
  agent: AgentSummary;
  href: string;
};

export function AgentCard({ agent, href }: AgentCardProps) {
  const isActive = agent.status === "active";

  return (
    <Card className={cn("border border-border", !isActive && "opacity-70")}>
      <CardHeader className="space-y-2 pb-2">
        <div className="flex items-center justify-between gap-2">
          <CardTitle className="text-base font-semibold">{agent.name}</CardTitle>
          <Badge
            variant="outline"
            className={cn(
              isActive ? "border-profit/30 text-profit" : "border-muted-foreground/40 text-muted-foreground"
            )}
          >
            {isActive ? "ATIVO" : "INATIVO"}
          </Badge>
        </div>
        <p className="text-data text-muted-foreground">{agent.description}</p>
      </CardHeader>
      <CardContent className="space-y-3 pt-0">
        <div className="flex flex-wrap gap-2 text-caption text-muted-foreground">
          <Badge variant="secondary" className="font-normal">
            {agent.type || "sem-tipo"}
          </Badge>
          {agent.markets.map((market) => (
            <Badge key={`${agent.id}-${market}`} variant="outline" className="font-normal">
              {market}
            </Badge>
          ))}
        </div>

        <Link
          href={href}
          className="inline-flex text-data font-medium text-primary underline-offset-4 hover:underline"
        >
          Ver detalhes
        </Link>
      </CardContent>
    </Card>
  );
}
