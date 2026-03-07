import { Button } from "../ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../ui/card";
import { Skeleton } from "../ui/skeleton";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "../ui/tooltip";
import { type DashboardAccuracyStatusData, formatPercent } from "../../lib/dashboard";

type AgentAccuracyCardProps = {
  data: DashboardAccuracyStatusData | null;
  isLoading: boolean;
  error: string | null;
  onRetry: () => void;
};

function AgentAccuracySkeleton() {
  return (
    <Card>
      <CardHeader>
        <Skeleton className="h-6 w-44" />
        <Skeleton className="h-4 w-64" />
      </CardHeader>
      <CardContent className="space-y-2">
        <Skeleton className="h-10 w-28" />
        <Skeleton className="h-4 w-48" />
      </CardContent>
    </Card>
  );
}

export function AgentAccuracyCard({ data, isLoading, error, onRetry }: AgentAccuracyCardProps) {
  if (isLoading) {
    return <AgentAccuracySkeleton />;
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Acertividade dos Agentes</CardTitle>
          <CardDescription>Falha ao carregar a acertividade.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-sm text-muted-foreground">{error}</p>
          <Button onClick={onRetry}>Tentar novamente</Button>
        </CardContent>
      </Card>
    );
  }

  const fallbackMessage = data?.fallbackMessage ?? "Disponivel quando agentes estiverem operacionais";

  return (
    <Card>
      <CardHeader>
        <CardTitle>Acertividade dos Agentes</CardTitle>
        <CardDescription>Qualidade das recomendacoes finalizadas.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {data?.accuracyAvailable ? (
          <>
            <p className="text-2xl font-semibold">{formatPercent(data.accuracyRatePct ?? 0)}</p>
            <p className="text-sm text-muted-foreground">
              Base de {data.accuracySampleSize} recomendacoes com resultado.
            </p>
          </>
        ) : (
          <p className="text-sm text-muted-foreground">{fallbackMessage}</p>
        )}

        <TooltipProvider>
          <Tooltip>
            <TooltipTrigger className="text-sm text-info underline underline-offset-2">
              Como calculamos
            </TooltipTrigger>
            <TooltipContent>
              {data?.accuracyFormulaHint ?? "acertos / recomendacoes_com_resultado * 100"}
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>
      </CardContent>
    </Card>
  );
}
