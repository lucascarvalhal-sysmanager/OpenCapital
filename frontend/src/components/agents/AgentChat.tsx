import { useEffect, useRef, useState } from "react";

import type { AgentStreamEvent } from "./types";

type AgentChatProps = {
  events: AgentStreamEvent[];
  connectionStatus: "idle" | "connecting" | "open" | "reconnecting" | "closed" | "error";
  connectionError: string | null;
  onSendMessage: (input: string) => void;
  onReconnect: () => void;
};

type ChatMessage = {
  role: "user" | "assistant" | "system";
  text: string;
};

function getAssistantTextFromEvent(event: AgentStreamEvent): string | null {
  if (event.type === "agent_thinking") {
    return "Analisando mercado...";
  }

  if (event.type === "agent_error") {
    const code = typeof event.payload.code === "string" ? event.payload.code : "ERRO";
    const detail = typeof event.payload.detail === "string" ? event.payload.detail : "Falha ao processar";
    return `${code}: ${detail}`;
  }

  if (event.type === "agent_response") {
    const result = event.payload.result;
    if (typeof result === "object" && result && "events" in result) {
      const resultEvents = (result as { events?: unknown[] }).events;
      if (Array.isArray(resultEvents)) {
        const visibleTexts = resultEvents
          .flatMap((entry) => {
            if (!entry || typeof entry !== "object") return [];
            const content = (entry as { content?: { parts?: unknown[] } }).content;
            if (!content || !Array.isArray(content.parts)) return [];
            return content.parts
              .map((part) => {
                if (!part || typeof part !== "object") return "";
                const text = (part as { text?: unknown }).text;
                return typeof text === "string" ? text.trim() : "";
              })
              .filter(Boolean);
          })
          .filter(Boolean);

        if (visibleTexts.length > 0) {
          return visibleTexts.join("\n\n");
        }

        const firstMessage = resultEvents
          .map((entry) => {
            if (!entry || typeof entry !== "object") return "";
            const message = (entry as { message?: unknown }).message;
            return typeof message === "string" ? message : "";
          })
          .find(Boolean);
        if (firstMessage) {
          return firstMessage;
        }
      }
    }
    return "Resposta recebida.";
  }

  return null;
}

export function AgentChat({
  events,
  connectionStatus,
  connectionError,
  onSendMessage,
  onReconnect,
}: AgentChatProps) {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "system",
      text: "Converse com seu agente. As respostas chegam em tempo real.",
    },
  ]);
  const processedEventsRef = useRef(0);
  const feedRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (events.length <= processedEventsRef.current) return;

    const nextEvents = events.slice(processedEventsRef.current);
    processedEventsRef.current = events.length;

    const nextMessages = nextEvents
      .map((event) => {
        const text = getAssistantTextFromEvent(event);
        if (!text) return null;
        return {
          role: event.type === "agent_error" ? "system" : "assistant",
          text,
        } as ChatMessage;
      })
      .filter((item): item is ChatMessage => item !== null);

    if (nextMessages.length > 0) {
      setMessages((prev) => [...prev, ...nextMessages]);
    }
  }, [events]);

  useEffect(() => {
    if (!feedRef.current) return;
    feedRef.current.scrollTop = feedRef.current.scrollHeight;
  }, [messages]);

  const statusLabel =
    connectionStatus === "open"
      ? "Online"
      : connectionStatus === "connecting"
        ? "Conectando"
        : connectionStatus === "reconnecting"
          ? "Reconectando"
          : connectionStatus === "error"
            ? "Erro"
            : "Offline";

  return (
    <div className="flex h-[65vh] min-h-[480px] flex-col rounded-2xl border bg-background/80">
      <div className="flex items-center justify-between border-b px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-2 w-2 rounded-full bg-emerald-500" />
          <p className="text-sm font-medium">Conversa com o agente</p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted-foreground">{statusLabel}</span>
          <button
            type="button"
            className="rounded-md border px-2 py-1 text-xs hover:bg-muted"
            onClick={onReconnect}
          >
            Reconectar
          </button>
        </div>
      </div>

      <div ref={feedRef} className="flex-1 space-y-3 overflow-y-auto px-4 py-4">
        {messages.map((message, index) => (
          <div key={`${message.role}-${index}`} className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={[
                "max-w-[85%] whitespace-pre-wrap rounded-2xl px-3 py-2 text-sm",
                message.role === "user"
                  ? "rounded-br-md bg-foreground text-background"
                  : message.role === "assistant"
                    ? "rounded-bl-md bg-muted text-foreground"
                    : "bg-amber-50 text-amber-900",
              ].join(" ")}
            >
              {message.text}
            </div>
          </div>
        ))}
      </div>

      <div className="border-t px-4 py-3">
        <div className="flex gap-2">
          <textarea
            className="h-12 flex-1 resize-none rounded-xl border bg-background p-3 text-sm"
            rows={2}
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Digite sua mensagem..."
            disabled={connectionStatus !== "open"}
          />
          <button
            type="button"
            className="rounded-xl bg-foreground px-4 py-2 text-sm font-medium text-background disabled:opacity-60"
            onClick={() => {
              if (!input.trim()) return;
              const value = input.trim();
              setMessages((prev) => [...prev, { role: "user", text: value }]);
              onSendMessage(value);
              setInput("");
            }}
            disabled={connectionStatus !== "open" || !input.trim()}
          >
            Enviar
          </button>
        </div>
        {connectionError ? <p className="mt-2 text-xs text-loss">{connectionError}</p> : null}
      </div>
    </div>
  );
}
