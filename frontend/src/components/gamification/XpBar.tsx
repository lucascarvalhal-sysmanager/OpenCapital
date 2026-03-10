"use client";

import { cn } from "@/lib/utils";
import type { GamificationProfile } from "@/hooks/use-gamification";

const RANK_COLORS: Record<string, { bar: string; text: string }> = {
  Trader: { bar: "bg-muted-foreground", text: "text-muted-foreground" },
  Analista: { bar: "bg-blue-500", text: "text-blue-500" },
  Estrategista: { bar: "bg-amber-500", text: "text-amber-500" },
  Mestre: { bar: "bg-purple-500", text: "text-purple-500" },
};

const RANK_ORDER = ["Trader", "Analista", "Estrategista", "Mestre"];

function getNextRank(current: string): string | null {
  const idx = RANK_ORDER.indexOf(current);
  if (idx < 0 || idx >= RANK_ORDER.length - 1) return null;
  return RANK_ORDER[idx + 1];
}

type XpBarProps = {
  profile: GamificationProfile;
};

export function XpBar({ profile }: XpBarProps) {
  const colors = RANK_COLORS[profile.rank] ?? RANK_COLORS.Trader;
  const nextRank = getNextRank(profile.rank);
  const isMaxRank = profile.nextRankThreshold === null;
  const progressPct = Math.min(profile.rankProgressPct, 100);

  return (
    <div className="space-y-2">
      {/* Rank label */}
      <div className="flex items-center justify-between">
        <span className={cn("text-sm font-semibold", colors.text)}>
          {profile.rank}
        </span>
        {nextRank && (
          <span className="text-xs text-muted-foreground">
            → {nextRank}
          </span>
        )}
        {isMaxRank && (
          <span className="text-xs text-purple-400">Rank máximo</span>
        )}
      </div>

      {/* Progress bar */}
      <div className="relative h-2.5 w-full overflow-hidden rounded-full bg-muted">
        <div
          className={cn(
            "h-full rounded-full transition-all duration-700 ease-out",
            colors.bar,
          )}
          style={{ width: `${progressPct}%` }}
        />
      </div>

      {/* XP labels */}
      <div className="flex items-center justify-between text-xs text-muted-foreground">
        <span>{profile.xp.toLocaleString("pt-BR")} XP</span>
        {!isMaxRank && profile.nextRankThreshold && (
          <span>{profile.nextRankThreshold.toLocaleString("pt-BR")} XP</span>
        )}
        {isMaxRank && (
          <span>100%</span>
        )}
      </div>
    </div>
  );
}
