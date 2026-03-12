"use client";

import { RefreshCw, Trophy } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useGamification } from "@/hooks/use-gamification";

import { DailyMissions } from "./DailyMissions";
import { Leaderboard } from "./Leaderboard";
import { StreakTracker } from "./StreakTracker";
import { XpBar } from "./XpBar";

function GamificationSkeleton() {
  return (
    <div className="rounded-xl border border-border/40 bg-card p-4">
      <div className="space-y-4">
        <Skeleton className="h-3 w-28" />
        <Skeleton className="h-2 w-full rounded-full" />
        <Skeleton className="h-6 w-16" />
        <div className="space-y-2">
          <Skeleton className="h-9 w-full rounded-lg" />
          <Skeleton className="h-9 w-full rounded-lg" />
        </div>
      </div>
    </div>
  );
}

export function GamificationSidebar() {
  const {
    profile,
    missions,
    streak,
    leaderboard,
    isLoading,
    error,
    completeMission,
    reload,
  } = useGamification();

  if (isLoading) return <GamificationSkeleton />;

  if (error) {
    return (
      <div className="rounded-xl border border-border/40 bg-card p-4">
        <div className="mb-2 flex items-center gap-2">
          <Trophy className="size-3.5 text-primary/50" />
          <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground/50">
            Gamificacao
          </span>
        </div>
        <p className="text-[12px] text-muted-foreground/60">{error}</p>
        <Button
          variant="outline"
          size="sm"
          onClick={() => void reload()}
          className="mt-2 h-7 border-border/15 text-[10px]"
        >
          <RefreshCw className="mr-1.5 size-2.5" />
          Tentar novamente
        </Button>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-border/40 bg-card transition-colors hover:bg-card/80">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-border/6 px-4 py-3">
        <div className="flex items-center gap-2">
          <Trophy className="size-3.5 text-primary/50" />
          <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground/50">
            Gamificacao
          </span>
        </div>
        {streak && <StreakTracker streak={streak} />}
      </div>

      <div className="space-y-4 p-4">
        {/* XP Progress */}
        {profile && <XpBar profile={profile} />}

        {/* Daily Missions */}
        <div className="space-y-2.5">
          <h4 className="text-[9px] font-bold uppercase tracking-[0.15em] text-muted-foreground/50">
            Missoes do dia
          </h4>
          <DailyMissions missions={missions} onComplete={completeMission} />
        </div>

        {/* Leaderboard */}
        {leaderboard && leaderboard.rankings.length > 0 && (
          <div className="space-y-2.5">
            <h4 className="text-[9px] font-bold uppercase tracking-[0.15em] text-muted-foreground/50">
              Ranking semanal
            </h4>
            <Leaderboard leaderboard={leaderboard} />
          </div>
        )}
      </div>
    </div>
  );
}
