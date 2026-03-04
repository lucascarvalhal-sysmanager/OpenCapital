"use client";

export type RealtimeConnectionStatus = "connecting" | "connected" | "reconnecting" | "offline";

export type AgentRealtimePayload = {
  type: "agent_update";
  timestamp: string;
  data: {
    userId: number;
    status: string;
    recommendation: string;
    result: string;
  };
};

type RealtimeCallbacks = {
  onStatus: (status: RealtimeConnectionStatus) => void;
  onMessage: (message: AgentRealtimePayload) => void;
};

function apiUrlToWsBase(apiUrl: string): string {
  if (apiUrl.startsWith("https://")) return apiUrl.replace("https://", "wss://");
  if (apiUrl.startsWith("http://")) return apiUrl.replace("http://", "ws://");
  return apiUrl;
}

export function connectAgentRealtime(callbacks: RealtimeCallbacks): () => void {
  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  const wsBase = apiUrlToWsBase(apiBase);
  let closedManually = false;
  let socket: WebSocket | null = null;
  let reconnectTimeout: ReturnType<typeof setTimeout> | null = null;

  const open = () => {
    callbacks.onStatus(socket ? "reconnecting" : "connecting");
    socket = new WebSocket(`${wsBase}/api/v1/ws/agents`);

    socket.onopen = () => {
      callbacks.onStatus("connected");
    };

    socket.onmessage = (event) => {
      try {
        const parsed = JSON.parse(event.data) as AgentRealtimePayload;
        callbacks.onMessage(parsed);
      } catch {
        // Ignore malformed payloads.
      }
    };

    socket.onclose = (event: CloseEvent) => {
      if (closedManually) {
        callbacks.onStatus("offline");
        return;
      }

      // Policy/auth closures should not loop forever on reconnect.
      if (event.code === 1008 || event.code === 1003) {
        callbacks.onStatus("offline");
        return;
      }

      callbacks.onStatus("reconnecting");
      reconnectTimeout = setTimeout(open, 1200);
    };
  };

  open();

  return () => {
    closedManually = true;
    if (reconnectTimeout) {
      clearTimeout(reconnectTimeout);
      reconnectTimeout = null;
    }
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.close(1000, "Component unmounted");
    } else if (socket) {
      socket.close();
    }
    callbacks.onStatus("offline");
  };
}
