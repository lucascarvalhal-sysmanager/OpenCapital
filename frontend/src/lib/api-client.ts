import { signOut } from "firebase/auth";

import { auth } from "./firebase";

type ApiOptions = {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  headers?: Record<string, string>;
};

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

function readCookie(name: string): string | null {
  if (typeof document === "undefined") {
    return null;
  }
  const cookies = document.cookie ? document.cookie.split("; ") : [];
  for (const entry of cookies) {
    const [key, ...rest] = entry.split("=");
    if (key === name) {
      return decodeURIComponent(rest.join("="));
    }
  }
  return null;
}

export async function resolveAuthToken(): Promise<string | null> {
  const currentUser = auth?.currentUser;
  if (currentUser) {
    return currentUser.getIdToken();
  }
  return readCookie("auth_token");
}

export async function apiRequest<T>(path: string, options: ApiOptions = {}): Promise<T> {
  const token = await resolveAuthToken();
  const baseUrl = process.env.NEXT_PUBLIC_API_URL;

  if (!baseUrl) {
    throw new Error("NEXT_PUBLIC_API_URL is not configured");
  }

  const response = await fetch(`${baseUrl}${path}`, {
    method: options.method ?? "GET",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers ?? {})
    },
    body: options.body ? JSON.stringify(options.body) : undefined
  });

  const text = await response.text();
  let payload: any = {};
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = {};
    }
  }
  if (!response.ok) {
    if (response.status === 401 && typeof window !== "undefined") {
      if (auth) {
        try { await signOut(auth); } catch { /* ignore signOut errors */ }
      }
      window.location.href = "/login";
      return new Promise<T>(() => {});
    }
    if (response.status === 403 && payload?.error?.code === "SUBSCRIPTION_REQUIRED" && typeof window !== "undefined") {
      window.location.href = "/renovacao";
      return new Promise<T>(() => {});
    }
    throw new ApiError(payload?.error?.detail ?? "Request failed", response.status, payload?.error?.code);
  }

  return payload.data as T;
}
