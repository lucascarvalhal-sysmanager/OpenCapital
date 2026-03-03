import { camelCase, snakeCase } from "change-case";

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

export async function apiClient<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;

  const headers: HeadersInit = {
    "Content-Type": "application/json",
    ...options.headers,
  };

  let body = options.body;
  if (body && typeof body === "string") {
    try {
      const parsed = JSON.parse(body);
      body = JSON.stringify(toSnakeCase(parsed as JsonValue));
    } catch {
      // Not JSON, send as-is
    }
  }

  const response = await fetch(url, {
    ...options,
    headers,
    body,
  });

  if (!response.ok) {
    let errorData;
    try {
      errorData = toCamelCase(await response.json() as JsonValue);
    } catch {
      throw new Error(`API error: ${response.status} ${response.statusText}`);
    }
    throw errorData;
  }

  const data = await response.json();
  return toCamelCase(data as JsonValue) as T;
}
