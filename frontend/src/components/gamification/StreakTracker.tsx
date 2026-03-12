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
    <div className="flex items-center gap-1.5">
      <div
        className={cn(
          "flex size-6 items-center justify-center rounded-md",
          isHot ? "bg-orange-500/10" : "bg-border/8",
        )}
      >
        <Flame
          className={cn(
            "size-3",
            isHot ? "text-orange-500/70" : "text-muted-foreground/50",
          )}
        />
      </div>
      <span
        className={cn(
          "font-mono text-[13px] font-bold tabular-nums leading-none",
          isHot ? "text-orange-500/70" : "text-foreground/50",
        )}
      >
        {streak.streak}
      </span>
      <span className="text-[9px] text-muted-foreground/40">
        {streak.streak === 1 ? "dia" : "dias"}
      </span>
    </div>
  );
}
