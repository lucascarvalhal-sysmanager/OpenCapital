import { Skeleton } from "../ui/skeleton";
import { formatDateTime } from "../../lib/dashboard";
import { cn } from "../../lib/utils";

type DataUpdateStatusProps = {
  lastDataUpdateAt: string | null;
  staleData: boolean;
  staleThresholdHours: number;
  lastPluggySyncAt?: string | null;
  isLoading?: boolean;
  error?: string | null;
};

function DataUpdateStatusSkeleton() {
  return (
    <div className="rounded-xl border border-border/40 bg-card p-4">
      <div className="space-y-2">
        <Skeleton className="h-3 w-36" />
        <Skeleton className="h-3 w-48" />
      </div>
    </div>
  );
}

export function DataUpdateStatus({
  lastDataUpdateAt,
  staleData,
  staleThresholdHours,
  lastPluggySyncAt,
  isLoading = false,
  error = null,
}: DataUpdateStatusProps) {
  if (isLoading) return <DataUpdateStatusSkeleton />;

  if (error) {
    return (
      <div className="rounded-xl border border-border/40 bg-card p-4">
        <div className="mb-1 flex items-center gap-2">
          <span className="inline-block size-[6px] rounded-full bg-caution/50" />
          <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground/50">
            Status de Atualizacao
          </span>
        </div>
        <p className="text-[12px] text-muted-foreground/60">{error}</p>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-border/40 bg-card p-4 transition-colors hover:bg-card/80">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span
            className={cn(
              "inline-block size-[6px] rounded-full",
              staleData ? "bg-caution" : "bg-profit animate-pulse-green",
            )}
          />
          <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground/50">
            Status de Atualizacao
          </span>
        </div>
        <span
          className={cn(
            "rounded-md px-2 py-0.5 text-[9px] font-bold uppercase tracking-wider",
            staleData
              ? "bg-caution/8 text-caution/60"
              : "bg-profit/8 text-profit/60",
          )}
        >
          {staleData ? `+${staleThresholdHours}h sem atualizar` : "Atualizado"}
        </span>
      </div>

      {lastDataUpdateAt && (
        <p className="mt-2 font-mono text-[11px] text-muted-foreground/50">
          {formatDateTime(lastDataUpdateAt)}
        </p>
      )}

      {lastPluggySyncAt && (
        <div className="mt-2 flex items-center gap-1.5">
          <span className="inline-block size-[5px] rounded-full bg-info/50" />
          <span className="font-mono text-[10px] text-muted-foreground/40">
            Pluggy: {formatDateTime(lastPluggySyncAt)}
          </span>
        </div>
      )}
    </div>
  );
}
