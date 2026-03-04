"use client";

import { apiClient } from "@/lib/api-client";
import { getAccessToken, refreshSession } from "@/lib/auth";

export type TraderProgressResponse = {
  userId: number;
  currentRank: string;
  xpTotal: number;
  nextRank: string | null;
  nextRankXp: number;
  xpToNextRank: number;
  progressPercent: number;
};

async function withAuth<T>(endpoint: string): Promise<T> {
  let accessToken = getAccessToken();
  if (!accessToken) {
    const csrfToken = document.cookie
      .split("; ")
      .find((entry) => entry.startsWith("csrf_token="))
      ?.split("=")[1];
    if (!csrfToken) {
      throw new Error("Sessao expirada");
    }
    accessToken = await refreshSession(decodeURIComponent(csrfToken));
  }

  try {
    const response = await apiClient<{
      data: T;
      error?: { code: string; detail: string } | null;
      meta: { timestamp: string; requestId: string };
    }>(endpoint, { method: "GET", authToken: accessToken });
    return response.data;
  } catch {
    const csrfToken = document.cookie
      .split("; ")
      .find((entry) => entry.startsWith("csrf_token="))
      ?.split("=")[1];
    if (!csrfToken) {
      throw new Error("Sessao expirada");
    }
    const refreshed = await refreshSession(decodeURIComponent(csrfToken));
    const retry = await apiClient<{
      data: T;
      error?: { code: string; detail: string } | null;
      meta: { timestamp: string; requestId: string };
    }>(endpoint, { method: "GET", authToken: refreshed });
    return retry.data;
  }
}

export async function getTraderProgress(): Promise<TraderProgressResponse> {
  return withAuth<TraderProgressResponse>("/api/v1/trader/gamification/progress");
}
