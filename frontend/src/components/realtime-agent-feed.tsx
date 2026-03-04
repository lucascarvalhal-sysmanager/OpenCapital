"use client";

import { useEffect, useMemo, useState } from "react";

import {
  connectAgentRealtime,
  type AgentRealtimePayload,
  type RealtimeConnectionStatus,
} from "@/lib/realtime";

type FeedEntry = {
  id: string;
  content: string;
  timestamp: string;
};

const STATUS_LABELS: Record<RealtimeConnectionStatus, string> = {
  connecting: "Conectando",
  connected: "Conectado",
  reconnecting: "Reconectando",
  offline: "Offline",
};

const STATUS_CLASS: Record<RealtimeConnectionStatus, string> = {
  connecting: "bg-yellow-500",
  connected: "bg-green-500",
  reconnecting: "bg-orange-500",
  offline: "bg-gray-400",
};

export function RealtimeAgentFeed() {
  const [status, setStatus] = useState<RealtimeConnectionStatus>("connecting");
  const [entries, setEntries] = useState<FeedEntry[]>([]);

  useEffect(() => {
    const disconnect = connectAgentRealtime({
      onStatus: setStatus,
      onMessage: (message: AgentRealtimePayload) => {
        const content = `${message.data.recommendation} (${message.data.result})`;
        setEntries((prev) => [
          { id: `${message.timestamp}-${prev.length}`, content, timestamp: message.timestamp },
          ...prev.slice(0, 19),
        ]);
      },
    });
    return disconnect;
  }, []);

  const statusText = useMemo(() => STATUS_LABELS[status], [status]);

  return (
    <section className="rounded-lg border border-border bg-card p-4" role="article">
      <div className="mb-3 flex items-center justify-between">
        <h1 className="text-xl font-semibold">Agentes em Tempo Real</h1>
        <div className="flex items-center gap-2" aria-live="polite" role="status">
          <span className={`h-2.5 w-2.5 rounded-full ${STATUS_CLASS[status]}`} aria-hidden="true" />
          <span className="text-sm text-muted-foreground">{statusText}</span>
        </div>
      </div>

      <p className="mb-3 text-sm text-muted-foreground">
        Feed de recomendacoes e status dos agentes com reconexao automatica.
      </p>

      <div
        role="log"
        aria-live="polite"
        aria-relevant="additions text"
        className="max-h-80 space-y-2 overflow-y-auto rounded border border-border bg-background p-3"
      >
        {entries.length === 0 ? (
          <p className="text-sm text-muted-foreground">Aguardando atualizacoes...</p>
        ) : (
          entries.map((entry) => (
            <div key={entry.id} className="rounded border border-border p-2">
              <p className="text-sm">{entry.content}</p>
              <p className="text-xs text-muted-foreground">{new Date(entry.timestamp).toLocaleString("pt-BR")}</p>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
