"use client";

import { apiClient } from "@/lib/api-client";
import { useAuthStore } from "@/stores/auth-store";

type LoginResponse = {
  data: {
    accessToken: string;
    role: string;
    userId: number;
    requiresTermsAcceptance: boolean;
    requiresAssessment: boolean;
  };
  error?: { code: string; detail: string } | null;
  meta: { timestamp: string; requestId: string };
};

type RefreshResponse = {
  data: {
    accessToken: string;
    role: string;
    userId: number;
    requiresTermsAcceptance: boolean;
    requiresAssessment: boolean;
  };
  error?: { code: string; detail: string } | null;
  meta: { timestamp: string; requestId: string };
};

function persistRoleCookie(role: string | null): void {
  if (typeof document === "undefined") return;
  if (role) {
    document.cookie = `user_role=${role}; Path=/; SameSite=Lax`;
  } else {
    document.cookie = "user_role=; Path=/; Max-Age=0; SameSite=Lax";
  }
}

function setAccessRevokedCookie(active: boolean): void {
  if (typeof document === "undefined") return;
  if (active) {
    document.cookie = "access_revoked=1; Path=/; SameSite=Lax";
  } else {
    document.cookie = "access_revoked=; Path=/; Max-Age=0; SameSite=Lax";
  }
}

type LoginResult = {
  requiresTermsAcceptance: boolean;
  requiresAssessment: boolean;
};

export type PrivacyRequest = {
  id: number;
  type: "export" | "deletion";
  status: "requested" | "processing" | "completed" | "failed";
  requestedAt: string;
  processedAt: string | null;
  expiresAt: string | null;
  downloadAvailable: boolean;
};

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const value = document.cookie
    .split("; ")
    .find((entry) => entry.startsWith(`${name}=`))
    ?.split("=")[1];
  return value ? decodeURIComponent(value) : null;
}

export async function login(email: string, password: string): Promise<LoginResult> {
  const response = await apiClient<LoginResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  useAuthStore.getState().setSession({
    accessToken: response.data.accessToken,
    role: response.data.role,
    userId: response.data.userId,
    requiresTermsAcceptance: response.data.requiresTermsAcceptance,
    requiresAssessment: response.data.requiresAssessment,
  });
  persistRoleCookie(response.data.role);
  setAccessRevokedCookie(false);
  return {
    requiresTermsAcceptance: response.data.requiresTermsAcceptance,
    requiresAssessment: response.data.requiresAssessment,
  };
}

export async function refreshSession(csrfToken: string): Promise<string> {
  const response = await apiClient<RefreshResponse>("/api/v1/auth/refresh", {
    method: "POST",
    headers: { "X-CSRF-Token": csrfToken },
  });
  useAuthStore.getState().setSession({
    accessToken: response.data.accessToken,
    role: response.data.role,
    userId: response.data.userId,
    requiresTermsAcceptance: response.data.requiresTermsAcceptance,
    requiresAssessment: response.data.requiresAssessment,
  });
  return response.data.accessToken;
}

export async function logout(csrfToken: string): Promise<void> {
  await apiClient("/api/v1/auth/logout", {
    method: "POST",
    headers: { "X-CSRF-Token": csrfToken },
  });
  useAuthStore.getState().clearSession();
  persistRoleCookie(null);
  setAccessRevokedCookie(false);
}

export function getAccessToken(): string | null {
  return useAuthStore.getState().accessToken;
}

export async function acceptTerms(
  acceptedTerms: boolean,
  acceptedPrivacy: boolean
): Promise<void> {
  const csrfToken = readCookie("csrf_token");
  if (!csrfToken) {
    throw new Error("CSRF token not found");
  }
  const response = await apiClient<{
    data: { status: string; requiresTermsAcceptance: boolean };
    error?: { code: string; detail: string } | null;
    meta: { timestamp: string; requestId: string };
  }>("/api/v1/auth/terms/accept", {
    method: "POST",
    headers: { "X-CSRF-Token": csrfToken },
    body: JSON.stringify({ acceptedTerms, acceptedPrivacy }),
  });
  useAuthStore.getState().setRequiresTermsAcceptance(response.data.requiresTermsAcceptance);
}

export async function submitAssessment(
  experienceYears: number,
  marketKnowledge: number,
  riskTolerance: number
): Promise<{ level: string }> {
  const csrfToken = readCookie("csrf_token");
  if (!csrfToken) {
    throw new Error("CSRF token not found");
  }
  const response = await apiClient<{
    data: {
      level: string;
      modePreference: string;
      educationContentLevel: string;
      requiresAssessment: boolean;
    };
    error?: { code: string; detail: string } | null;
    meta: { timestamp: string; requestId: string };
  }>("/api/v1/auth/assessment/submit", {
    method: "POST",
    headers: { "X-CSRF-Token": csrfToken },
    body: JSON.stringify({ experienceYears, marketKnowledge, riskTolerance }),
  });
  useAuthStore.getState().setRequiresAssessment(response.data.requiresAssessment);
  useAuthStore.getState().setAssessmentLevel(response.data.level);
  return { level: response.data.level };
}

export async function getPrivacyStatus(): Promise<PrivacyRequest[]> {
  const response = await apiClient<{
    data: { requests: PrivacyRequest[] };
    error?: { code: string; detail: string } | null;
    meta: { timestamp: string; requestId: string };
  }>("/api/v1/auth/privacy/status", {
    method: "GET",
  });
  return response.data.requests;
}

export async function requestPrivacyExport(): Promise<{
  status: string;
  request: PrivacyRequest;
}> {
  const csrfToken = readCookie("csrf_token");
  if (!csrfToken) {
    throw new Error("CSRF token not found");
  }
  const response = await apiClient<{
    data: { status: string; request: PrivacyRequest };
    error?: { code: string; detail: string } | null;
    meta: { timestamp: string; requestId: string };
  }>("/api/v1/auth/privacy/export", {
    method: "POST",
    headers: { "X-CSRF-Token": csrfToken },
  });
  return response.data;
}

export async function requestPrivacyDeletion(): Promise<{
  status: string;
  processingDeadline: string;
  request: PrivacyRequest;
}> {
  const csrfToken = readCookie("csrf_token");
  if (!csrfToken) {
    throw new Error("CSRF token not found");
  }
  const response = await apiClient<{
    data: { status: string; processingDeadline: string; request: PrivacyRequest };
    error?: { code: string; detail: string } | null;
    meta: { timestamp: string; requestId: string };
  }>("/api/v1/auth/privacy/delete", {
    method: "POST",
    headers: { "X-CSRF-Token": csrfToken },
  });
  return response.data;
}

export async function getPrivacyExportDownload(
  requestId: number
): Promise<{ fileName: string; contentType: string; contentBase64: string }> {
  const response = await apiClient<{
    data: {
      requestId: number;
      fileName: string;
      contentType: string;
      contentBase64: string;
    };
    error?: { code: string; detail: string } | null;
    meta: { timestamp: string; requestId: string };
  }>(`/api/v1/auth/privacy/export/${requestId}/download`, {
    method: "GET",
  });
  return {
    fileName: response.data.fileName,
    contentType: response.data.contentType,
    contentBase64: response.data.contentBase64,
  };
}
