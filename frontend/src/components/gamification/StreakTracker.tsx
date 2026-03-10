"use client";

import { Flame } from "lucide-react";

import { cn } from "@/lib/utils";
import type { StreakData } from "@/hooks/use-gamification";

type StreakTrackerProps = {
  streak: StreakData;
};

export function StreakTracker({ streak }: StreakTrackerProps) {
  const isHot = streak.streak >= 7;

  return (
    <div className="flex items-center gap-2">
      <div
        className={cn(
          "flex size-8 items-center justify-center rounded-lg",
          isHot ? "bg-orange-500/15" : "bg-muted",
        )}
      >
        <Flame
          className={cn(
            "size-4",
            isHot ? "text-orange-500" : "text-muted-foreground",
          )}
        />
      </div>
      <div>
        <span
          className={cn(
            "text-lg font-bold tabular-nums leading-none",
            isHot ? "text-orange-500" : "text-foreground",
          )}
        >
          {streak.streak}
        </span>
        <span className="ml-1 text-xs text-muted-foreground">
          {streak.streak === 1 ? "dia" : "dias"}
        </span>
      </div>
    </div>
  );
}
