"use client";

import { useState } from "react";
import { CheckCircle, Circle, Loader2, Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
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
      <p className="text-xs text-muted-foreground">
        Nenhuma missão disponível hoje.
      </p>
    );
  }

  return (
    <div className="space-y-2">
      {missions.map((mission) => {
        const completed = mission.progress?.completed;
        const isThisLoading = loadingId === mission.id;

        return (
          <div
            key={mission.id}
            className={cn(
              "flex items-center gap-3 rounded-lg border px-3 py-2.5 transition-colors",
              completed
                ? "border-profit/20 bg-profit/5"
                : "border-border/60 bg-card",
            )}
          >
            {/* Status icon */}
            {completed ? (
              <CheckCircle className="size-4 shrink-0 text-profit" />
            ) : (
              <Circle className="size-4 shrink-0 text-muted-foreground/40" />
            )}

            {/* Content */}
            <div className="min-w-0 flex-1">
              <p
                className={cn(
                  "truncate text-sm font-medium",
                  completed && "text-muted-foreground line-through",
                )}
              >
                {mission.title}
              </p>
            </div>

            {/* XP badge */}
            <Badge
              variant="outline"
              className={cn(
                "shrink-0 text-[10px] font-semibold tabular-nums",
                completed
                  ? "border-profit/30 text-profit"
                  : "border-border text-muted-foreground",
              )}
            >
              <Sparkles className="mr-0.5 size-2.5" />
              {mission.xpReward} XP
            </Badge>

            {/* Complete button */}
            {!completed && (
              <Button
                size="sm"
                variant="ghost"
                className="h-7 shrink-0 px-2 text-xs"
                disabled={isThisLoading}
                onClick={() => void handleComplete(mission.id)}
              >
                {isThisLoading ? (
                  <Loader2 className="size-3 animate-spin" />
                ) : (
                  "Completar"
                )}
              </Button>
            )}
          </div>
        );
      })}
    </div>
  );
}
