"use client";

import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";

import { Skeleton } from "@/components/ui/skeleton";
import { getTraderProgress } from "@/lib/gamification";

const RANK_ORDER: Record<string, number> = {
  Trader: 1,
  Analista: 2,
  Estrategista: 3,
  Elite: 4,
};

type TraderProgressCardProps = {
  compact?: boolean;
};

export function TraderProgressCard({ compact = false }: TraderProgressCardProps) {
  const previousRank = useRef<string | null>(null);
  const [rankUpMessage, setRankUpMessage] = useState<string | null>(null);

  const query = useQuery({
    queryKey: ["trader-progress"],
    queryFn: getTraderProgress,
    refetchOnWindowFocus: false,
  });

  useEffect(() => {
    if (!query.data) return;

    const current = query.data.currentRank;
    if (previousRank.current === null) {
      previousRank.current = current;
      return;
    }

    const currentOrder = RANK_ORDER[current] ?? 0;
    const previousOrder = RANK_ORDER[previousRank.current] ?? 0;
    if (currentOrder > previousOrder) {
      const showTimeout = setTimeout(() => {
        setRankUpMessage(`Parabens! Voce subiu para o rank ${current}.`);
      }, 0);
      const hideTimeout = setTimeout(() => {
        setRankUpMessage(null);
      }, 4000);
      previousRank.current = current;
      return () => {
        clearTimeout(showTimeout);
        clearTimeout(hideTimeout);
      };
    }

    previousRank.current = current;
  }, [query.data]);

  if (query.isLoading) {
    return (
      <section className="rounded-lg border border-border bg-card p-4" role="article">
        <h2 className="text-lg font-semibold">{compact ? "Jornada" : "Progressao do Trader"}</h2>
        <Skeleton className="mt-3 h-6 w-32" />
        <Skeleton className="mt-2 h-4 w-24" />
        <Skeleton className="mt-3 h-3 w-full" />
      </section>
    );
  }

  if (query.isError || !query.data) {
    return (
      <section className="rounded-lg border border-border bg-card p-4" role="article">
        <h2 className="text-lg font-semibold">{compact ? "Jornada" : "Progressao do Trader"}</h2>
        <p role="alert" className="mt-2 text-sm text-destructive">
          Nao foi possivel carregar o progresso.
        </p>
      </section>
    );
  }

  const data = query.data;

  return (
    <section className="rounded-lg border border-border bg-card p-4" role="article">
      <h2 className="text-lg font-semibold">{compact ? "Jornada" : "Progressao do Trader"}</h2>

      {rankUpMessage ? (
        <p role="status" aria-live="polite" className="mt-2 rounded bg-green-50 px-2 py-1 text-xs text-green-700">
          {rankUpMessage}
        </p>
      ) : null}

      <div className="mt-3 space-y-1">
        <p className="text-sm text-muted-foreground">Rank atual</p>
        <p className="text-xl font-semibold">{data.currentRank}</p>
      </div>

      <div className="mt-2 space-y-1">
        <p className="text-sm text-muted-foreground">XP acumulado</p>
        <p className="text-lg font-semibold">{data.xpTotal}</p>
      </div>

      <div className="mt-3">
        <div className="mb-1 flex items-center justify-between text-xs text-muted-foreground">
          <span>Proximo rank: {data.nextRank ?? "Maximo"}</span>
          <span>{data.progressPercent}%</span>
        </div>
        <div
          role="progressbar"
          aria-label="Progresso para o proximo rank"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={data.progressPercent}
          className="h-2 w-full overflow-hidden rounded bg-muted"
        >
          <div
            className="h-full bg-primary transition-[width]"
            style={{ width: `${data.progressPercent}%` }}
          />
        </div>
      </div>

      <p className="mt-2 text-xs text-muted-foreground">
        {data.nextRank ? `Faltam ${data.xpToNextRank} XP para ${data.nextRank}.` : "Voce atingiu o rank maximo."}
      </p>
    </section>
  );
}
