"use client";

import { useState } from "react";
import { Check, Loader2 } from "lucide-react";

import { cn } from "@/lib/utils";
import type { Mission } from "@/hooks/use-gamification";

type DailyMissionsProps = {
  missions: Mission[];
  onComplete: (missionId: string) => Promise<unknown>;
};

export function DailyMissions({ missions, onComplete }: DailyMissionsProps) {
  const [loadingId, setLoadingId] = useState<string | null>(null);

  async function handleComplete(missionId: string) {
    setLoadingId(missionId);
    try {
      await onComplete(missionId);
    } finally {
      setLoadingId(null);
    }
  }

  if (missions.length === 0) {
    return (
      <p className="text-[11px] text-muted-foreground/50">
        Nenhuma missao disponivel hoje.
      </p>
    );
  }

  return (
    <div className="space-y-1.5">
      {missions.map((mission) => {
        const completed = mission.progress?.completed;
        const isThisLoading = loadingId === mission.id;

        return (
          <div
            key={mission.id}
            className={cn(
              "flex items-center gap-2.5 rounded-lg px-3 py-2 transition-colors",
              completed
                ? "bg-profit/5"
                : "bg-border/5 hover:bg-border/8",
            )}
          >
            {/* Status indicator */}
            <div
              className={cn(
                "flex size-5 shrink-0 items-center justify-center rounded-full border",
                completed
                  ? "border-profit/30 bg-profit/10"
                  : "border-border/15",
              )}
            >
              {completed && <Check className="size-2.5 text-profit" />}
            </div>

            {/* Title */}
            <span
              className={cn(
                "min-w-0 flex-1 truncate text-[12px]",
                completed
                  ? "text-muted-foreground/50 line-through"
                  : "text-foreground/60",
              )}
            >
              {mission.title}
            </span>

            {/* XP badge */}
            <span
              className={cn(
                "shrink-0 rounded-md px-1.5 py-0.5 font-mono text-[9px] font-bold",
                completed
                  ? "bg-profit/8 text-profit/50"
                  : "bg-primary/8 text-primary/40",
              )}
            >
              +{mission.xpReward}
            </span>

            {/* Complete button */}
            {!completed && (
              <button
                type="button"
                disabled={isThisLoading}
                onClick={() => void handleComplete(mission.id)}
                className="shrink-0 rounded-md border border-border/10 px-2 py-1 text-[10px] text-muted-foreground/50 transition-colors hover:bg-card/20 hover:text-foreground/60 disabled:opacity-40"
              >
                {isThisLoading ? (
                  <Loader2 className="size-2.5 animate-spin" />
                ) : (
                  "Completar"
                )}
              </button>
            )}
          </div>
        );
      })}
    </div>
  );
}
