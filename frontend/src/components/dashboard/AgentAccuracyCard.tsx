import { Activity, CheckCircle2, RefreshCw, ShieldCheck, Target, Zap } from "lucide-react";

import { Button } from "../ui/button";
import { Skeleton } from "../ui/skeleton";
import { type DashboardAccuracyStatusData, formatPercent } from "../../lib/dashboard";
import { cn } from "../../lib/utils";

type AgentAccuracyCardProps = {
  data: DashboardAccuracyStatusData | null;
  isLoading: boolean;
  error: string | null;
  onRetry: () => void;
};

function AgentAccuracySkeleton() {
  return (
    <div className="rounded-xl border border-border/40 bg-card p-5">
      <div className="space-y-4">
        <Skeleton className="h-3 w-36" />
        <Skeleton className="h-10 w-24" />
        <div className="grid grid-cols-3 gap-2">
          <Skeleton className="h-14 w-full rounded-lg" />
          <Skeleton className="h-14 w-full rounded-lg" />
          <Skeleton className="h-14 w-full rounded-lg" />
        </div>
        <Skeleton className="h-6 w-full rounded-lg" />
      </div>
    </div>
  );
}

function getConfidenceLevel(totalCalls: number): { label: string; color: string; bgColor: string } {
  if (totalCalls >= 30) return { label: "Alta confianca", color: "text-profit", bgColor: "bg-profit/10" };
  if (totalCalls >= 10) return { label: "Confianca moderada", color: "text-amber-400", bgColor: "bg-amber-400/10" };
  if (totalCalls > 0) return { label: "Amostra inicial", color: "text-muted-foreground/60", bgColor: "bg-muted/30" };
  return { label: "Coletando dados", color: "text-muted-foreground/50", bgColor: "bg-muted/20" };
}

function getSuccessColor(pct: number | null): string {
  if (pct === null) return "text-muted-foreground/30";
  if (pct >= 90) return "text-profit";
  if (pct >= 70) return "text-amber-400";
  return "text-loss";
}

export function AgentAccuracyCard({ data, isLoading, error, onRetry }: AgentAccuracyCardProps) {
  if (isLoading) return <AgentAccuracySkeleton />;

  if (error) {
    return (
      <div className="rounded-xl border border-border/40 bg-card p-5">
        <div className="mb-2 flex items-center gap-2">
          <Target className="size-3.5 text-primary/50" />
          <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground/50">
            Assertividade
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

  const available = data?.accuracyAvailable ?? false;
  const successPct = data?.successRatePct ?? null;
  const totalCalls = data?.totalCalls ?? 0;
  const totalResults = data?.totalResults ?? 0;
  const accuracyPct = data?.accuracyRatePct ?? null;
  const sampleSize = data?.accuracySampleSize ?? 0;
  const confidence = getConfidenceLevel(totalCalls);

  return (
    <div className="rounded-xl border border-border/40 bg-card p-5 transition-colors hover:bg-card/80">
      {/* Header */}
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Target className="size-3.5 text-primary/50" />
          <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground/50">
            Agentes de IA
          </span>
        </div>
        <span className="flex items-center gap-1 rounded-full bg-profit/8 px-2 py-0.5 text-[9px] font-semibold text-profit/70">
          <span className="inline-block size-1 rounded-full bg-profit animate-pulse-green" />
          Ativo
        </span>
      </div>

      {/* Main metric — Success Rate */}
      <div className="mb-4">
        <p className={cn(
          "font-mono text-[28px] font-bold tracking-tighter leading-none",
          getSuccessColor(successPct),
        )}>
          {successPct !== null ? formatPercent(successPct) : "—"}
        </p>
        <p className="mt-1.5 text-[11px] text-muted-foreground/40">
          Taxa de sucesso das execucoes
        </p>
      </div>

      {/* Metric cards */}
      <div className="grid grid-cols-3 gap-2">
        <div className="rounded-lg border border-border/20 bg-background/50 px-2.5 py-2">
          <div className="flex items-center gap-1 mb-1">
            <Zap className="size-2.5 text-primary/40" />
            <span className="text-[8px] font-semibold uppercase tracking-wider text-muted-foreground/40">
              Chamadas
            </span>
          </div>
          <p className="font-mono text-[15px] font-semibold text-foreground/75">
            {totalCalls.toLocaleString("pt-BR")}
          </p>
        </div>
        <div className="rounded-lg border border-border/20 bg-background/50 px-2.5 py-2">
          <div className="flex items-center gap-1 mb-1">
            <Activity className="size-2.5 text-primary/40" />
            <span className="text-[8px] font-semibold uppercase tracking-wider text-muted-foreground/40">
              Resultados
            </span>
          </div>
          <p className="font-mono text-[15px] font-semibold text-foreground/75">
            {totalResults.toLocaleString("pt-BR")}
          </p>
        </div>
        <div className="rounded-lg border border-border/20 bg-background/50 px-2.5 py-2">
          <div className="flex items-center gap-1 mb-1">
            <CheckCircle2 className="size-2.5 text-primary/40" />
            <span className="text-[8px] font-semibold uppercase tracking-wider text-muted-foreground/40">
              Acertos
            </span>
          </div>
          <p className="font-mono text-[15px] font-semibold text-profit/80">
            {sampleSize > 0 && accuracyPct !== null
              ? Math.round(sampleSize * accuracyPct / 100)
              : "—"}
          </p>
        </div>
      </div>

      {/* Confidence indicator */}
      <div className={cn(
        "mt-3 flex items-center gap-2 rounded-lg px-3 py-2",
        confidence.bgColor,
      )}>
        <ShieldCheck className={cn("size-3.5 shrink-0", confidence.color)} />
        <span className={cn("text-[10px] font-medium", confidence.color)}>
          {confidence.label}
        </span>
        {available && accuracyPct !== null && (
          <>
            <span className="text-[10px] text-muted-foreground/30">·</span>
            <span className="text-[10px] text-muted-foreground/40">
              {formatPercent(accuracyPct)} assertividade
            </span>
          </>
        )}
      </div>
    </div>
  );
}
