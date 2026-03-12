import { RefreshCw, Target } from "lucide-react";

import { Button } from "../ui/button";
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
    <div className="rounded-xl border border-border/40 bg-card p-4">
      <div className="space-y-3">
        <Skeleton className="h-3 w-32" />
        <Skeleton className="h-7 w-20" />
        <Skeleton className="h-3 w-40" />
      </div>
    </div>
  );
}

export function AgentAccuracyCard({ data, isLoading, error, onRetry }: AgentAccuracyCardProps) {
  if (isLoading) return <AgentAccuracySkeleton />;

  if (error) {
    return (
      <div className="rounded-xl border border-border/40 bg-card p-4">
        <div className="mb-2 flex items-center gap-2">
          <Target className="size-3.5 text-primary/50" />
          <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground/50">
            Acertividade
          </span>
        </div>
        <p className="text-[12px] text-muted-foreground/60">{error}</p>
        <Button
          variant="outline"
          size="sm"
          onClick={onRetry}
          className="mt-2 h-7 border-border/15 text-[10px]"
        >
          <RefreshCw className="mr-1.5 size-2.5" />
          Tentar novamente
        </Button>
      </div>
    );
  }

  const fallbackMessage = data?.fallbackMessage ?? "Disponivel quando agentes estiverem operacionais";

  return (
    <div className="rounded-xl border border-border/40 bg-card p-4 transition-colors hover:bg-card/80">
      <div className="mb-3 flex items-center gap-2">
        <Target className="size-3.5 text-primary/50" />
        <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground/50">
          Acertividade dos Agentes
        </span>
      </div>

      {data?.accuracyAvailable ? (
        <>
          <p className="font-mono text-[22px] font-semibold tracking-tight text-foreground/80">
            {formatPercent(data.accuracyRatePct ?? 0)}
          </p>
          <p className="mt-1 text-[11px] text-muted-foreground/50">
            Base de <span className="font-mono">{data.accuracySampleSize}</span> recomendacoes
          </p>
        </>
      ) : (
        <p className="text-[12px] text-muted-foreground/50">{fallbackMessage}</p>
      )}

      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger className="mt-2 text-[10px] text-primary/40 underline underline-offset-2 transition-colors hover:text-primary/70">
            Como calculamos
          </TooltipTrigger>
          <TooltipContent>
            <span className="font-mono text-[11px]">
              {data?.accuracyFormulaHint ?? "acertos / recomendacoes_com_resultado * 100"}
            </span>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>
    </div>
  );
}
