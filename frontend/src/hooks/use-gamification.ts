"use client";

import { useCallback, useEffect, useState } from "react";

import { apiRequest } from "@/lib/api-client";

export type GamificationProfile = {
  xp: number;
  rank: string;
  nextRankThreshold: number | null;
  xpToNextRank: number;
  rankProgressPct: number;
};

export type MissionProgress = {
  completed: boolean;
  completedAt: string | null;
  xpEarned: number;
};

export type Mission = {
  id: string;
  title: string;
  description: string;
  xpReward: number;
  type: string;
  isActive: boolean;
  progress: MissionProgress;
};

export type StreakData = {
  streak: number;
  streakUpdated: boolean;
  streakLastDate: string;
};

export type CompleteMissionResult = {
  alreadyCompleted: boolean;
  missionId: string;
  xpEarned: number;
  xpResult: { xpTotal: number; rank: string; rankUp: boolean };
};

export type LeaderboardEntry = {
  position: number;
  userId: string;
  displayName: string;
  xp: number;
  rank: string;
};

export type LeaderboardData = {
  period: string;
  rankings: LeaderboardEntry[];
  updatedAt: string | null;
  myPosition: { position: number; xp: number; rank: string } | null;
};

export function useGamification() {
  const [profile, setProfile] = useState<GamificationProfile | null>(null);
  const [missions, setMissions] = useState<Mission[]>([]);
  const [streak, setStreak] = useState<StreakData | null>(null);
  const [leaderboard, setLeaderboard] = useState<LeaderboardData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [profileData, missionsData, streakData, leaderboardData] = await Promise.all([
        apiRequest<GamificationProfile>("/api/v1/gamification/me"),
        apiRequest<Mission[]>("/api/v1/gamification/missions?type=daily"),
        apiRequest<StreakData>("/api/v1/gamification/check-streak", { method: "POST" }),
        apiRequest<LeaderboardData>("/api/v1/gamification/leaderboard"),
      ]);
      setProfile(profileData);
      setMissions(missionsData);
      setStreak(streakData);
      setLeaderboard(leaderboardData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar gamificação");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const completeMission = useCallback(
    async (missionId: string): Promise<CompleteMissionResult | null> => {
      try {
        const result = await apiRequest<CompleteMissionResult>(
          `/api/v1/gamification/missions/${missionId}/complete`,
          { method: "POST" },
        );

        // Update local mission state
        setMissions((prev) =>
          prev.map((m) =>
            m.id === missionId
              ? { ...m, progress: { completed: true, completedAt: new Date().toISOString(), xpEarned: result.xpEarned } }
              : m,
          ),
        );

        // Update profile with new XP if available
        if (result.xpResult) {
          setProfile((prev) =>
            prev
              ? {
                  ...prev,
                  xp: result.xpResult.xpTotal,
                  rank: result.xpResult.rank,
                }
              : prev,
          );
        }

        return result;
      } catch (err) {
        setError(err instanceof Error ? err.message : "Falha ao completar missão");
        return null;
      }
    },
    [],
  );

  return {
    profile,
    missions,
    streak,
    leaderboard,
    isLoading,
    error,
    completeMission,
    reload: loadAll,
  };
}
