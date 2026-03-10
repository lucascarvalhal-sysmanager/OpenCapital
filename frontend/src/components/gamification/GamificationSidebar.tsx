"use client";

import { RefreshCw, Trophy } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useGamification } from "@/hooks/use-gamification";

import { DailyMissions } from "./DailyMissions";
import { Leaderboard } from "./Leaderboard";
import { StreakTracker } from "./StreakTracker";
import { XpBar } from "./XpBar";

function GamificationSkeleton() {
  return (
    <Card>
      <CardHeader>
        <Skeleton className="h-5 w-32" />
      </CardHeader>
      <CardContent className="space-y-4">
        <Skeleton className="h-2.5 w-full rounded-full" />
        <Skeleton className="h-8 w-20" />
        <div className="space-y-2">
          <Skeleton className="h-10 w-full rounded-lg" />
          <Skeleton className="h-10 w-full rounded-lg" />
        </div>
      </CardContent>
    </Card>
  );
}

export function GamificationSidebar() {
  const { profile, missions, streak, leaderboard, isLoading, error, completeMission, reload } =
    useGamification();

  if (isLoading) {
    return <GamificationSkeleton />;
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Trophy className="size-4 text-primary" />
            <CardTitle>Gamificação</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-data text-muted-foreground">{error}</p>
          <Button variant="outline" size="sm" onClick={() => void reload()}>
            <RefreshCw className="mr-1.5 size-3" />
            Tentar novamente
          </Button>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Trophy className="size-4 text-primary" />
            <CardTitle>Gamificação</CardTitle>
          </div>
          {streak && <StreakTracker streak={streak} />}
        </div>
      </CardHeader>

      <CardContent className="space-y-5">
        {/* XP Progress */}
        {profile && <XpBar profile={profile} />}

        {/* Daily Missions */}
        <div className="space-y-2">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Missões do dia
          </h4>
          <DailyMissions missions={missions} onComplete={completeMission} />
        </div>

        {/* Leaderboard */}
        {leaderboard && leaderboard.rankings.length > 0 && (
          <div className="space-y-2">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Ranking semanal
            </h4>
            <Leaderboard leaderboard={leaderboard} />
          </div>
        )}
      </CardContent>
    </Card>
  );
}
