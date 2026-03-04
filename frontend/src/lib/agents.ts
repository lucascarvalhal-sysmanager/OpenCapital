"use client";

import { apiClient } from "@/lib/api-client";
import { getAccessToken, refreshSession } from "@/lib/auth";

export type AgentRegistryItem = {
  id: number;
  name: string;
  description: string;
  status: "active" | "inactive";
  actionLabel: string;
  markets: string[];
};

export type AgentsRegistryResponse = {
  items: AgentRegistryItem[];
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
    }>(endpoint, {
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
    const retry = await apiClient<{
      data: T;
      error?: { code: string; detail: string } | null;
      meta: { timestamp: string; requestId: string };
    }>(endpoint, {
      method: "GET",
      authToken: refreshed,
    });
    return retry.data;
  }
}

export async function getAgentsRegistry(): Promise<AgentsRegistryResponse> {
  return withAuth<AgentsRegistryResponse>("/api/v1/agents");
}
