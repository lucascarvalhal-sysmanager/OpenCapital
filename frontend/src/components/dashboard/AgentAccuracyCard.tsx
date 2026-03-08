import { Target } from "lucide-react";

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
          <div className="flex items-center gap-2">
            <Target className="size-4 text-primary" />
            <CardTitle>Acertividade dos Agentes</CardTitle>
          </div>
          <CardDescription>Falha ao carregar a acertividade.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-data text-muted-foreground">{error}</p>
          <Button onClick={onRetry}>Tentar novamente</Button>
        </CardContent>
      </Card>
    );
  }

  const fallbackMessage = data?.fallbackMessage ?? "Disponivel quando agentes estiverem operacionais";

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Target className="size-4 text-primary" />
          <CardTitle>Acertividade dos Agentes</CardTitle>
        </div>
        <CardDescription>Qualidade das recomendacoes finalizadas.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {data?.accuracyAvailable ? (
          <>
            <p className="font-mono text-price-lg text-foreground">
              {formatPercent(data.accuracyRatePct ?? 0)}
            </p>
            <p className="text-data text-muted-foreground">
              Base de <span className="font-mono">{data.accuracySampleSize}</span> recomendacoes com resultado.
            </p>
          </>
        ) : (
          <p className="text-data text-muted-foreground">{fallbackMessage}</p>
        )}

        <TooltipProvider>
          <Tooltip>
            <TooltipTrigger className="text-data text-info underline underline-offset-2">
              Como calculamos
            </TooltipTrigger>
            <TooltipContent>
              <span className="text-mono-sm font-mono">
                {data?.accuracyFormulaHint ?? "acertos / recomendacoes_com_resultado * 100"}
              </span>
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>
      </CardContent>
    </Card>
  );
}
