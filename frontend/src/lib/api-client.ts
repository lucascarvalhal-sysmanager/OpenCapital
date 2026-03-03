import { camelCase, snakeCase } from "change-case";
import type { z } from "zod/v4";

type JsonValue =
  | string
  | number
  | boolean
  | null
  | JsonValue[]
  | { [key: string]: JsonValue };

function transformKeys(
  obj: JsonValue,
  transformer: (key: string) => string
): JsonValue {
  if (obj === null || typeof obj !== "object") return obj;
  if (Array.isArray(obj)) return obj.map((item) => transformKeys(item, transformer));

  const result: Record<string, JsonValue> = {};
  for (const [key, value] of Object.entries(obj)) {
    result[transformer(key)] = transformKeys(value as JsonValue, transformer);
  }
  return result;
}

export function toSnakeCase(obj: JsonValue): JsonValue {
  return transformKeys(obj, snakeCase);
}

export function toCamelCase(obj: JsonValue): JsonValue {
  return transformKeys(obj, camelCase);
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export class ApiClientError extends Error {
  status: number;
  code?: string;
  detail: string;

  constructor(status: number, detail: string, code?: string) {
    super(`API error ${status}: ${detail}`);
    this.status = status;
    this.code = code;
    this.detail = detail;
  }
}

export async function apiClient<T>(
  endpoint: string,
  options: RequestInit & { schema?: z.ZodType<T>; authToken?: string } = {}
): Promise<T> {
  const { schema, authToken, ...fetchOptions } = options;
  const url = `${API_BASE_URL}${endpoint}`;

  const headers: HeadersInit = {
    "Content-Type": "application/json",
    ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
    ...fetchOptions.headers,
  };

  let body = fetchOptions.body;
  if (body && typeof body === "string") {
    try {
      const parsed = JSON.parse(body);
      body = JSON.stringify(toSnakeCase(parsed as JsonValue));
    } catch {
      // Not JSON, send as-is
    }
  }

  const response = await fetch(url, {
    ...fetchOptions,
    headers,
    body,
    credentials: fetchOptions.credentials ?? "include",
  });

  if (!response.ok) {
    let detail: string;
    let code: string | undefined;
    try {
      const errorBody = toCamelCase(await response.json() as JsonValue) as Record<string, unknown>;
      const err = errorBody?.error as Record<string, string> | undefined;
      detail = err?.detail ?? response.statusText;
      code = err?.code;
    } catch {
      detail = response.statusText;
    }

    if (
      response.status === 403 &&
      code === "ACCESS_REVOKED" &&
      typeof window !== "undefined"
    ) {
      try {
        const { useAuthStore } = await import("@/stores/auth-store");
        useAuthStore.getState().clearSession();
      } catch {
        // Ignore store cleanup failure in non-browser runtimes.
      }
      document.cookie = "user_role=; Path=/; Max-Age=0; SameSite=Lax";
      document.cookie = "access_revoked=1; Path=/; SameSite=Lax";
      window.location.assign("/access-revoked");
    }

    const error = new ApiClientError(response.status, detail, code);
    throw error;
  }

  const raw = await response.json();
  const camelized = toCamelCase(raw as JsonValue) as T;

  if (schema) {
    return schema.parse(camelized);
  }

  return camelized;
}
