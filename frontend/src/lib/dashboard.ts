"use client";

import { apiClient } from "@/lib/api-client";
import { getAccessToken, refreshSession } from "@/lib/auth";

export type PerformancePoint = {
  date: string;
  portfolioValue: number;
  cdiValue: number;
};

export type PerformanceResponse = {
  userId: number;
  period: "7d" | "30d" | "90d" | "all";
  portfolioVsCdi: PerformancePoint[];
  accuracyRate: number;
  pnlAbsolute: number;
  pnlPercent: number;
};

export async function getDashboardPerformance(
  period: "7d" | "30d" | "90d" | "all"
): Promise<PerformanceResponse> {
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
      data: PerformanceResponse;
      error?: { code: string; detail: string } | null;
      meta: { timestamp: string; requestId: string };
    }>(`/api/v1/trader/dashboard/performance?period=${period}`, {
      method: "GET",
      authToken: accessToken,
    });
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
    const retryResponse = await apiClient<{
      data: PerformanceResponse;
      error?: { code: string; detail: string } | null;
      meta: { timestamp: string; requestId: string };
    }>(`/api/v1/trader/dashboard/performance?period=${period}`, {
      method: "GET",
      authToken: refreshed,
    });
    return retryResponse.data;
  }
}
