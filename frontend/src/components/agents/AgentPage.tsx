import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

import type { AgentDetail } from "./types";

type AgentPageProps = {
  agent: AgentDetail | null;
  isLoading: boolean;
  error: string | null;
  isEngineUnavailable?: boolean;
  onRetryEngineCheck?: () => void;
  isCheckingEngine?: boolean;
};

export function AgentPage({
  agent,
  isLoading,
  error,
  isEngineUnavailable = false,
  onRetryEngineCheck,
  isCheckingEngine = false,
}: AgentPageProps) {
  if (isLoading) {
    return (
      <div className="space-y-3">
        <Skeleton className="h-10 w-60" />
        <Skeleton className="h-28 w-full" />
      </div>
    );
  }

  if (error) {
    return <p className="text-sm text-loss">{error}</p>;
  }

  if (!agent) {
    return <p className="text-sm text-muted-foreground">Agente nao encontrado</p>;
  }

  return (
    <section className="space-y-4">
      <header>
        <h1 className="text-2xl font-bold">{agent.name}</h1>
        <p className="text-sm text-muted-foreground">{agent.description}</p>
      </header>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Detalhes do agente</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <p><strong>Tipo:</strong> {agent.type || "-"}</p>
          <p><strong>Mercados:</strong> {agent.markets.join(", ") || "-"}</p>
          <p><strong>Status:</strong> {agent.status}</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Configuracoes</CardTitle>
        </CardHeader>
        <CardContent>
          <pre className="overflow-auto rounded-md bg-muted p-3 text-xs">{JSON.stringify(agent.config, null, 2)}</pre>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Interacao em breve</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {isEngineUnavailable ? (
              <p className="text-sm text-loss">Agente temporariamente indisponivel</p>
            ) : (
              <p className="text-sm text-muted-foreground">
                Este espaco sera usado para interacao em tempo real quando os agentes estiverem operacionais.
              </p>
            )}
            {onRetryEngineCheck ? (
              <button
                type="button"
                onClick={onRetryEngineCheck}
                className="inline-flex rounded-md border px-3 py-1 text-sm font-medium hover:bg-muted disabled:opacity-60"
                disabled={isCheckingEngine}
              >
                {isCheckingEngine ? "Verificando..." : "Tentar novamente"}
              </button>
            ) : null}
          </div>
        </CardContent>
      </Card>
    </section>
  );
}
