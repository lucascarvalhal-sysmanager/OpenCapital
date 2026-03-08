"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import type { AgentStreamEvent } from "@/components/agents/types";
import { createAgentWebSocket } from "@/lib/websocket-client";

type UseWebSocketOptions = {
  agentId: string;
  enabled?: boolean;
  onEvent?: (event: AgentStreamEvent) => void;
};

type ConnectionStatus = "idle" | "connecting" | "open" | "reconnecting" | "closed" | "error";

type AgentRequestMessage = {
  input: string;
  session_id?: string | null;
  image_base64?: string | null;
};

const MAX_RETRIES = 8;
const BACKOFF_MIN_MS = 500;
const BACKOFF_MAX_MS = 10_000;

function nextBackoffMs(attempt: number): number {
  const exp = Math.min(BACKOFF_MAX_MS, BACKOFF_MIN_MS * 2 ** Math.max(0, attempt - 1));
  const jitter = Math.floor(Math.random() * 250);
  return exp + jitter;
}

export function useWebSocket({ agentId, enabled = true, onEvent }: UseWebSocketOptions) {
  const [status, setStatus] = useState<ConnectionStatus>("idle");
  const [error, setError] = useState<string | null>(null);

  const socketRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const reconnectAttemptsRef = useRef<number>(0);
  const closedByUserRef = useRef<boolean>(false);
  const onEventRef = useRef<UseWebSocketOptions["onEvent"]>(onEvent);
  const connectRef = useRef<() => void>(() => {});

  useEffect(() => {
    onEventRef.current = onEvent;
  }, [onEvent]);

  const clearReconnectTimer = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }
  }, []);

  const closeSocket = useCallback(() => {
    const socket = socketRef.current;
    if (socket) {
      socket.onopen = null;
      socket.onmessage = null;
      socket.onerror = null;
      socket.onclose = null;
      socket.close();
      socketRef.current = null;
    }
  }, []);

  const connect = useCallback(async () => {
    if (!enabled || !agentId) return;

    clearReconnectTimer();
    closeSocket();
    setStatus(reconnectAttemptsRef.current > 0 ? "reconnecting" : "connecting");

    try {
      const socket = await createAgentWebSocket(agentId);
      socketRef.current = socket;

      socket.onopen = () => {
        reconnectAttemptsRef.current = 0;
        setError(null);
        setStatus("open");
      };

      socket.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data) as AgentStreamEvent;
          onEventRef.current?.(payload);
        } catch {
          setError("Mensagem invalida recebida no stream");
        }
      };

      socket.onerror = () => {
        setStatus("error");
        setError("Erro de conexao em tempo real");
      };

      socket.onclose = () => {
        socketRef.current = null;
        if (closedByUserRef.current || !enabled) {
          setStatus("closed");
          return;
        }

        reconnectAttemptsRef.current += 1;
        if (reconnectAttemptsRef.current > MAX_RETRIES) {
          setStatus("error");
          setError("Nao foi possivel reconectar ao stream");
          return;
        }

        setStatus("reconnecting");
        const delay = nextBackoffMs(reconnectAttemptsRef.current);
        reconnectTimeoutRef.current = setTimeout(() => {
          connectRef.current();
        }, delay);
      };
    } catch (err) {
      setStatus("error");
      setError(err instanceof Error ? err.message : "Falha ao iniciar stream");
    }
  }, [agentId, clearReconnectTimer, closeSocket, enabled]);

  useEffect(() => {
    connectRef.current = () => {
      void connect();
    };
  }, [connect]);

  useEffect(() => {
    if (!enabled || !agentId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setStatus("idle");
      return;
    }

    closedByUserRef.current = false;
    void connect();

    return () => {
      closedByUserRef.current = true;
      clearReconnectTimer();
      closeSocket();
      setStatus("closed");
    };
  }, [agentId, clearReconnectTimer, closeSocket, connect, enabled]);

  const sendAgentRequest = useCallback((message: AgentRequestMessage): boolean => {
    const socket = socketRef.current;
    if (!socket || socket.readyState !== WebSocket.OPEN) {
      return false;
    }
    socket.send(JSON.stringify({ type: "agent_request", payload: message }));
    return true;
  }, []);

  const reconnect = useCallback(() => {
    reconnectAttemptsRef.current = 0;
    closedByUserRef.current = false;
    void connect();
  }, [connect]);

  return {
    status,
    error,
    isConnected: status === "open",
    sendAgentRequest,
    reconnect,
  };
}
