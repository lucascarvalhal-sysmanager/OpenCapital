"use client";

import { apiClient } from "@/lib/api-client";
import { getAccessToken, refreshSession } from "@/lib/auth";

export type OperationItem = {
  id: number;
  userId: number;
  date: string;
  asset: string;
  market: "b3" | "indice" | "cripto";
  type: "compra" | "venda";
  entry: number;
  exit: number;
  result: number;
  agentResponsible: string | null;
  agentRecommendation: string | null;
};

export type OperationsResponse = {
  items: OperationItem[];
  page: number;
  pageSize: number;
  total: number;
  totalPages: number;
};

export type OperationsQuery = {
  startDate?: string;
  endDate?: string;
  asset?: string;
  market?: "b3" | "indice" | "cripto" | "";
  result?: "lucro" | "prejuizo" | "";
  sortBy?: "date" | "asset" | "market" | "result";
  sortOrder?: "asc" | "desc";
  page?: number;
  pageSize?: number;
};

export type OperationsCsvResponse = {
  fileName: string;
  contentType: string;
  content: string;
};

function toQueryString(query: OperationsQuery): string {
  const params = new URLSearchParams();
  if (query.startDate) params.set("startDate", query.startDate);
  if (query.endDate) params.set("endDate", query.endDate);
  if (query.asset) params.set("asset", query.asset);
  if (query.market) params.set("market", query.market);
  if (query.result) params.set("result", query.result);
  if (query.sortBy) params.set("sortBy", query.sortBy);
  if (query.sortOrder) params.set("sortOrder", query.sortOrder);
  if (query.page) params.set("page", String(query.page));
  if (query.pageSize) params.set("pageSize", String(query.pageSize));
  const str = params.toString();
  return str ? `?${str}` : "";
}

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

export async function getTraderOperations(query: OperationsQuery): Promise<OperationsResponse> {
  return withAuth<OperationsResponse>(`/api/v1/trader/operations${toQueryString(query)}`);
}

export async function getTraderOperationsCsv(query: OperationsQuery): Promise<OperationsCsvResponse> {
  return withAuth<OperationsCsvResponse>(`/api/v1/trader/operations/export${toQueryString(query)}`);
}

