"use client";

import { Crown, Medal, Trophy } from "lucide-react";

import { cn } from "@/lib/utils";
import type { LeaderboardData } from "@/hooks/use-gamification";

type LeaderboardProps = {
  leaderboard: LeaderboardData;
};

const PODIUM_ICONS = [Crown, Trophy, Medal] as const;
const PODIUM_COLORS = [
  "text-amber-400",
  "text-muted-foreground",
  "text-orange-600",
];

export function Leaderboard({ leaderboard }: LeaderboardProps) {
  const { rankings, myPosition } = leaderboard;

  if (rankings.length === 0) {
    return (
      <p className="text-xs text-muted-foreground">
        Nenhum ranking disponivel ainda.
      </p>
    );
  }

  const top5 = rankings.slice(0, 5);

  return (
    <div className="space-y-1.5">
      {top5.map((entry) => {
        const Icon = entry.position <= 3 ? PODIUM_ICONS[entry.position - 1] : null;
        const podiumColor = entry.position <= 3 ? PODIUM_COLORS[entry.position - 1] : "";

        return (
          <div
            key={entry.userId}
            className={cn(
              "flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-sm",
              entry.position <= 3 ? "bg-muted/50" : "",
            )}
          >
            {/* Position */}
            <span className="w-5 shrink-0 text-center">
              {Icon ? (
                <Icon className={cn("mx-auto size-3.5", podiumColor)} />
              ) : (
                <span className="text-xs font-medium text-muted-foreground">
                  {entry.position}
                </span>
              )}
            </span>

            {/* Name */}
            <span className="min-w-0 flex-1 truncate text-sm">
              {entry.displayName}
            </span>

            {/* XP */}
            <span className="shrink-0 text-xs tabular-nums text-muted-foreground">
              {entry.xp.toLocaleString("pt-BR")} XP
            </span>
          </div>
        );
      })}

      {/* My position if not in top 5 */}
      {myPosition && myPosition.position > 5 && (
        <div key="my-position" className="space-y-1.5">
          <div className="flex items-center gap-2 px-2.5 py-0.5">
            <span className="text-xs text-muted-foreground/50">···</span>
          </div>
          <div className="flex items-center gap-2 rounded-lg border border-primary/20 bg-primary/5 px-2.5 py-1.5 text-sm">
            <span className="w-5 shrink-0 text-center text-xs font-semibold text-primary">
              {myPosition.position}
            </span>
            <span className="min-w-0 flex-1 truncate text-sm font-medium">
              Voce
            </span>
            <span className="shrink-0 text-xs tabular-nums text-muted-foreground">
              {myPosition.xp.toLocaleString("pt-BR")} XP
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
