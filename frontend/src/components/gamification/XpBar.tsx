"use client";

import { cn } from "@/lib/utils";
import type { GamificationProfile } from "@/hooks/use-gamification";

const RANK_COLORS: Record<string, { bar: string; text: string; bg: string }> = {
  Trader: { bar: "bg-muted-foreground/40", text: "text-muted-foreground/60", bg: "bg-muted-foreground/8" },
  Analista: { bar: "bg-info", text: "text-info", bg: "bg-info/8" },
  Estrategista: { bar: "bg-caution", text: "text-caution", bg: "bg-caution/8" },
  Mestre: { bar: "bg-purple-500", text: "text-purple-400", bg: "bg-purple-500/8" },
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
      {/* Rank + next */}
      <div className="flex items-center justify-between">
        <span
          className={cn(
            "rounded-md px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider",
            colors.text,
            colors.bg,
          )}
        >
          {profile.rank}
        </span>
        {nextRank && (
          <span className="text-[10px] text-muted-foreground/40">
            → {nextRank}
          </span>
        )}
        {isMaxRank && (
          <span className="text-[10px] text-purple-400/50">Rank maximo</span>
        )}
      </div>

      {/* Progress bar */}
      <div className="relative h-1.5 w-full overflow-hidden rounded-full bg-border/10">
        <div
          className={cn(
            "h-full rounded-full transition-all duration-700 ease-out",
            colors.bar,
          )}
          style={{ width: `${progressPct}%` }}
        />
      </div>

      {/* XP labels */}
      <div className="flex items-center justify-between font-mono text-[10px] text-muted-foreground/40">
        <span>{profile.xp.toLocaleString("pt-BR")} XP</span>
        {!isMaxRank && profile.nextRankThreshold && (
          <span>{profile.nextRankThreshold.toLocaleString("pt-BR")} XP</span>
        )}
        {isMaxRank && <span>100%</span>}
      </div>
    </div>
  );
}
