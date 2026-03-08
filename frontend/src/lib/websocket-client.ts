import { resolveAuthToken } from "./api-client";

function resolveWsBaseUrl(): string {
  const explicit = process.env.NEXT_PUBLIC_WS_URL;
  if (explicit) {
    return explicit.replace(/\/+$/, "");
  }

  const apiUrl = process.env.NEXT_PUBLIC_API_URL;
  if (!apiUrl) {
    throw new Error("NEXT_PUBLIC_API_URL is not configured");
  }
  return apiUrl.replace(/^http/i, "ws").replace(/\/+$/, "");
}

export async function createAgentWebSocket(agentId: string): Promise<WebSocket> {
  const token = await resolveAuthToken();
  if (!token) {
    throw new Error("Usuario nao autenticado para abrir websocket");
  }

  const base = resolveWsBaseUrl();
  const url = new URL(`${base}/api/v1/agents/${encodeURIComponent(agentId)}/stream`);
  url.searchParams.set("token", token);
  return new WebSocket(url.toString());
}
