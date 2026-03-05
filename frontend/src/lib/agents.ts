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

export type AgentSessionStartResponse = {
  agentName: string;
  sessionId: string;
  status: "created";
  state: {
    userName: string;
    investmentProfile: string;
    investmentMode: string;
    experienceYears: number | null;
    riskToleranceLevel: number | null;
    marketKnowledge: number | null;
  };
};

export type AgentInvokeResponse = {
  agentName: string;
  sessionId: string;
  status: "success" | "degraded";
  result?: unknown;
  message?: string;
};

async function withAuth<T>(endpoint: string, options?: { method?: "GET" | "POST"; body?: unknown }): Promise<T> {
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
      method: options?.method ?? "GET",
      body: options?.body ? JSON.stringify(options.body) : undefined,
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
      method: options?.method ?? "GET",
      body: options?.body ? JSON.stringify(options.body) : undefined,
      authToken: refreshed,
    });
    return retry.data;
  }
}

export async function getAgentsRegistry(): Promise<AgentsRegistryResponse> {
  return withAuth<AgentsRegistryResponse>("/api/v1/agents");
}

export async function startAgentSession(agentName: string): Promise<AgentSessionStartResponse> {
  return withAuth<AgentSessionStartResponse>("/api/v1/agents/sessions", {
    method: "POST",
    body: { agentName },
  });
}

export async function invokeAgentMessage(params: {
  agentName: string;
  sessionId?: string;
  message: string;
}): Promise<AgentInvokeResponse> {
  return withAuth<AgentInvokeResponse>("/api/v1/agents/invoke", {
    method: "POST",
    body: {
      agentName: params.agentName,
      sessionId: params.sessionId,
      inputData: { input: { message: params.message } },
    },
  });
}
