"use client";

import { Crown, Medal, Trophy } from "lucide-react";

import { cn } from "@/lib/utils";
import type { LeaderboardData } from "@/hooks/use-gamification";

type LeaderboardProps = {
  leaderboard: LeaderboardData;
};

const PODIUM_ICONS = [Crown, Trophy, Medal] as const;
const PODIUM_COLORS = [
  "text-amber-400/70",
  "text-muted-foreground/40",
  "text-orange-600/50",
];

export function Leaderboard({ leaderboard }: LeaderboardProps) {
  const { rankings, myPosition } = leaderboard;

  if (rankings.length === 0) {
    return (
      <p className="text-[11px] text-muted-foreground/50">
        Nenhum ranking disponivel ainda.
      </p>
    );
  }

  const top5 = rankings.slice(0, 5);

  return (
    <div className="space-y-1">
      {top5.map((entry) => {
        const Icon =
          entry.position <= 3 ? PODIUM_ICONS[entry.position - 1] : null;
        const podiumColor =
          entry.position <= 3 ? PODIUM_COLORS[entry.position - 1] : "";

        return (
          <div
            key={entry.userId}
            className={cn(
              "flex items-center gap-2.5 rounded-lg px-2.5 py-1.5",
              entry.position <= 3 && "bg-border/5",
            )}
          >
            {/* Position */}
            <span className="w-5 shrink-0 text-center">
              {Icon ? (
                <Icon className={cn("mx-auto size-3", podiumColor)} />
              ) : (
                <span className="font-mono text-[10px] text-muted-foreground/40">
                  {entry.position}
                </span>
              )}
            </span>

            {/* Name */}
            <span className="min-w-0 flex-1 truncate text-[12px] text-foreground/50">
              {entry.displayName}
            </span>

            {/* XP */}
            <span className="shrink-0 font-mono text-[10px] text-muted-foreground/40">
              {entry.xp.toLocaleString("pt-BR")}
            </span>
          </div>
        );
      })}

      {/* My position if not in top 5 */}
      {myPosition && myPosition.position > 5 && (
        <>
          <div className="px-2.5 py-0.5">
            <span className="text-[10px] text-muted-foreground/30">···</span>
          </div>
          <div className="flex items-center gap-2.5 rounded-lg border border-primary/10 bg-primary/5 px-2.5 py-1.5">
            <span className="w-5 shrink-0 text-center font-mono text-[10px] font-bold text-primary/50">
              {myPosition.position}
            </span>
            <span className="min-w-0 flex-1 truncate text-[12px] font-medium text-foreground/60">
              Voce
            </span>
            <span className="shrink-0 font-mono text-[10px] text-muted-foreground/50">
              {myPosition.xp.toLocaleString("pt-BR")}
            </span>
          </div>
        </>
      )}
    </div>
  );
}
