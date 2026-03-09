import { useCallback, useEffect, useRef, useState } from "react";
import { AlertCircle, Bot, ImagePlus, RefreshCw, Send, User, Wifi, WifiOff, X } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent } from "@/components/ui/dialog";

import { ChatMarkdown } from "./ChatMarkdown";
import { StructuredResult } from "./renderers";
import type { AgentStreamEvent } from "./types";

type AgentChatProps = {
  events: AgentStreamEvent[];
  connectionStatus: "idle" | "connecting" | "open" | "reconnecting" | "closed" | "error";
  connectionError: string | null;
  onSendMessage: (input: string, imageBase64?: string | null) => void;
  onReconnect: () => void;
  agentName?: string;
};

type StructuredData = {
  kind: string;
  data: unknown;
  rendererKey?: string | null;
};

type ChatMessage = {
  role: "user" | "assistant" | "system";
  text: string;
  imageBase64?: string | null;
  imageMimeType?: string | null;
  structured?: StructuredData | null;
};

function normalizeBase64ForDataUrl(value: string): string {
  // Some contracts may send base64url (using "_" and "-"), which browsers do not accept in data URLs.
  const normalized = value.replace(/-/g, "+").replace(/_/g, "/");
  const padding = normalized.length % 4;
  if (padding === 0) return normalized;
  return normalized + "=".repeat(4 - padding);
}

function buildImageDataUrl(imageBase64: string, imageMimeType?: string | null): string {
  const mime = typeof imageMimeType === "string" && imageMimeType.trim() ? imageMimeType : "image/png";
  return `data:${mime};base64,${normalizeBase64ForDataUrl(imageBase64)}`;
}

type EventParseResult = {
  text: string | null;
  structured: StructuredData | null;
};

function parseAssistantEvent(event: AgentStreamEvent): EventParseResult {
  const empty: EventParseResult = { text: null, structured: null };

  if (event.type === "agent_thinking") {
    return empty;
  }

  if (event.type === "agent_error") {
    const code = typeof event.payload.code === "string" ? event.payload.code : "ERRO";
    const detail = typeof event.payload.detail === "string" ? event.payload.detail : "Falha ao processar";
    return { text: `${code}: ${detail}`, structured: null };
  }

  if (event.type === "agent_response") {
    const result = event.payload.result;
    if (!result || typeof result !== "object") return empty;

    // Canonical envelope: {kind, data, renderer_key?}
    const canonical = result as { kind?: string; data?: unknown; renderer_key?: string | null };
    if (typeof canonical.kind === "string" && "data" in canonical) {
      if (canonical.kind === "structured_json") {
        // data may arrive as a parsed object or a JSON string — handle both
        let parsed = canonical.data;
        if (typeof parsed === "string") {
          try {
            parsed = JSON.parse(parsed);
          } catch {
            // Not valid JSON — fall through to markdown
          }
        }
        if (parsed && typeof parsed === "object") {
          return {
            text: null,
            structured: { kind: canonical.kind, data: parsed, rendererKey: canonical.renderer_key },
          };
        }
      }
      // Markdown canonical (or structured_json that couldn't be parsed)
      const text = typeof canonical.data === "string" ? canonical.data : JSON.stringify(canonical.data, null, 2);
      return { text, structured: null };
    }

    // Legacy ADK events: {events: [...]}
    if ("events" in result) {
      const resultEvents = (result as { events?: unknown[] }).events;
      if (Array.isArray(resultEvents)) {
        const visibleTexts = resultEvents
          .flatMap((entry) => {
            if (!entry || typeof entry !== "object") return [];
            const content = (entry as { content?: { parts?: unknown[] } }).content;
            if (!content || !Array.isArray(content.parts)) return [];
            return content.parts
              .filter((part) => {
                if (!part || typeof part !== "object") return false;
                if ((part as { thought?: unknown }).thought === true) return false;
                return true;
              })
              .map((part) => {
                const text = (part as { text?: unknown }).text;
                return typeof text === "string" ? text.trim() : "";
              })
              .filter(Boolean);
          })
          .filter(Boolean);

        if (visibleTexts.length > 0) {
          return { text: visibleTexts.join("\n\n"), structured: null };
        }

        const firstMessage = resultEvents
          .map((entry) => {
            if (!entry || typeof entry !== "object") return "";
            const message = (entry as { message?: unknown }).message;
            return typeof message === "string" ? message : "";
          })
          .find(Boolean);
        if (firstMessage) {
          return { text: firstMessage, structured: null };
        }
      }
    }
    return empty;
  }

  return empty;
}

function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = reader.result as string;
      // Strip the data:image/...;base64, prefix
      const base64 = result.includes(",") ? result.split(",")[1] : result;
      resolve(base64);
    };
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

const CONNECTION_CONFIG = {
  open: { label: "Online", variant: "default" as const, icon: Wifi },
  connecting: { label: "Conectando...", variant: "secondary" as const, icon: RefreshCw },
  reconnecting: { label: "Reconectando...", variant: "secondary" as const, icon: RefreshCw },
  error: { label: "Erro", variant: "destructive" as const, icon: WifiOff },
  closed: { label: "Offline", variant: "outline" as const, icon: WifiOff },
  idle: { label: "Offline", variant: "outline" as const, icon: WifiOff },
} as const;

function ThinkingIndicator() {
  return (
    <div className="flex gap-2.5">
      <div className="flex size-7 shrink-0 items-center justify-center rounded-lg bg-muted">
        <Bot className="size-3.5 text-primary" />
      </div>
      <div className="flex items-center gap-2 rounded-xl bg-muted px-3.5 py-2.5">
        <span className="text-data text-muted-foreground">Pensando</span>
        <span className="flex gap-0.5">
          <span className="size-1.5 animate-bounce rounded-full bg-muted-foreground/60 [animation-delay:0ms]" />
          <span className="size-1.5 animate-bounce rounded-full bg-muted-foreground/60 [animation-delay:150ms]" />
          <span className="size-1.5 animate-bounce rounded-full bg-muted-foreground/60 [animation-delay:300ms]" />
        </span>
      </div>
    </div>
  );
}

export function AgentChat({
  events,
  connectionStatus,
  connectionError,
  onSendMessage,
  onReconnect,
  agentName = "Agente",
}: AgentChatProps) {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [pendingImage, setPendingImage] = useState<string | null>(null);
  const [pendingImageMimeType, setPendingImageMimeType] = useState<string | null>(null);
  const [pendingImageName, setPendingImageName] = useState<string | null>(null);
  const [lightboxImage, setLightboxImage] = useState<{ base64: string; mimeType?: string | null } | null>(null);
  const processedEventsRef = useRef(0);
  const feedRef = useRef<HTMLDivElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (events.length <= processedEventsRef.current) return;

    const nextEvents = events.slice(processedEventsRef.current);
    processedEventsRef.current = events.length;

    const newMessages: ChatMessage[] = [];

    for (const event of nextEvents) {
      if (event.type === "agent_thinking") {
        continue;
      }

      // Handle user messages from session history
      const userMessage = event.payload["_user_message"];
      const userImage = event.payload["_user_image"];
      const userImageMimeType = event.payload["_user_image_mime_type"];
      if (typeof userMessage === "string" || typeof userImage === "string") {
        newMessages.push({
          role: "user",
          text: typeof userMessage === "string" ? userMessage : "",
          imageBase64: typeof userImage === "string" ? userImage : null,
          imageMimeType: typeof userImageMimeType === "string" ? userImageMimeType : null,
        });
        continue;
      }

      const parsed = parseAssistantEvent(event);
      if (parsed.text || parsed.structured) {
        newMessages.push({
          role: event.type === "agent_error" ? "system" : "assistant",
          text: parsed.text ?? "",
          structured: parsed.structured,
        });
      }
    }

    if (newMessages.length > 0) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setMessages((prev) => [...prev, ...newMessages]);
    }
  }, [events]);

  const isThinking = events.length > 0 && events[events.length - 1]?.type === "agent_thinking";

  useEffect(() => {
    if (!feedRef.current) return;
    feedRef.current.scrollTop = feedRef.current.scrollHeight;
  }, [messages, isThinking]);

  const isConnected = connectionStatus === "open";
  const isConnecting = connectionStatus === "connecting" || connectionStatus === "reconnecting";
  const connConfig = CONNECTION_CONFIG[connectionStatus];
  const StatusIcon = connConfig.icon;

  function handleSend() {
    if (!input.trim() && !pendingImage) return;
    const value = input.trim();
    setMessages((prev) => [
      ...prev,
      { role: "user", text: value, imageBase64: pendingImage, imageMimeType: pendingImageMimeType },
    ]);
    onSendMessage(value, pendingImage);
    setInput("");
    setPendingImage(null);
    setPendingImageMimeType(null);
    setPendingImageName(null);
    textareaRef.current?.focus();
  }

  const handleImageSelect = useCallback(async (file: File) => {
    if (!file.type.startsWith("image/")) return;
    const base64 = await fileToBase64(file);
    setPendingImage(base64);
    setPendingImageMimeType(file.type || "image/png");
    setPendingImageName(file.name);
  }, []);

  function clearPendingImage() {
    setPendingImage(null);
    setPendingImageMimeType(null);
    setPendingImageName(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-border px-4 py-3">
        <div className="flex items-center gap-2.5">
          <div className="flex size-8 items-center justify-center rounded-lg bg-primary/10">
            <Bot className="size-4 text-primary" />
          </div>
          <div>
            <p className="text-data font-medium leading-none">{agentName}</p>
            <p className="mt-0.5 text-caption text-muted-foreground">Interacao em tempo real</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={connConfig.variant} className="gap-1">
            <StatusIcon className={`size-3 ${isConnecting ? "animate-spin" : ""}`} />
            {connConfig.label}
          </Badge>
          {!isConnected && !isConnecting && (
            <Button variant="outline" size="icon-xs" onClick={onReconnect}>
              <RefreshCw className="size-3" />
            </Button>
          )}
        </div>
      </div>

      {/* Messages */}
      <div ref={feedRef} className="min-h-0 flex-1 overflow-y-auto">
        <div className="space-y-4 px-4 py-4">
          {messages.length === 0 && !isThinking && (
            <div className="flex flex-col items-center justify-center py-12 text-center">
              <div className="mb-3 flex size-12 items-center justify-center rounded-2xl bg-primary/10">
                <Bot className="size-6 text-primary" />
              </div>
              <p className="text-data font-medium text-foreground">Converse com seu agente</p>
              <p className="mt-1 max-w-xs text-caption text-muted-foreground">
                Envie uma mensagem para iniciar a conversa. As respostas chegam em tempo real.
              </p>
            </div>
          )}

          {messages.map((message, index) => (
            <div
              key={`${message.role}-${index}`}
              className={`flex gap-2.5 ${message.role === "user" ? "flex-row-reverse" : "flex-row"}`}
            >
              {message.role !== "user" && (
                <div className="flex size-7 shrink-0 items-center justify-center rounded-lg bg-muted">
                  {message.role === "system" ? (
                    <AlertCircle className="size-3.5 text-caution" />
                  ) : (
                    <Bot className="size-3.5 text-primary" />
                  )}
                </div>
              )}
              {message.role === "user" && (
                <div className="flex size-7 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                  <User className="size-3.5 text-primary" />
                </div>
              )}
              <div
                className={[
                  "max-w-[80%] overflow-hidden rounded-xl px-3.5 py-2.5 text-data leading-relaxed",
                  message.role === "user"
                    ? "bg-primary text-primary-foreground"
                    : message.role === "assistant"
                      ? "bg-muted text-foreground"
                      : "border border-caution/20 bg-caution/10 text-caution",
                ].join(" ")}
              >
                {message.imageBase64 && (
                  <button
                    type="button"
                    className={`block cursor-zoom-in ${message.text ? "mb-2" : ""}`}
                    onClick={() =>
                      setLightboxImage({ base64: message.imageBase64!, mimeType: message.imageMimeType })
                    }
                  >
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={buildImageDataUrl(message.imageBase64, message.imageMimeType)}
                      alt="Imagem enviada"
                      className="max-h-48 rounded-lg object-contain transition-opacity hover:opacity-80"
                    />
                  </button>
                )}
                {message.structured ? (
                  <StructuredResult
                    kind={message.structured.kind}
                    data={message.structured.data}
                    rendererKey={message.structured.rendererKey}
                  />
                ) : message.text ? (
                  message.role === "user" ? (
                    <span className="whitespace-pre-wrap">{message.text}</span>
                  ) : (
                    <ChatMarkdown>{message.text}</ChatMarkdown>
                  )
                ) : null}
              </div>
            </div>
          ))}

          {isThinking && <ThinkingIndicator />}
        </div>
      </div>

      {/* Connection error */}
      {connectionError && (
        <div className="flex items-center gap-2 border-t border-destructive/20 bg-destructive/5 px-4 py-2">
          <AlertCircle className="size-3.5 text-destructive" />
          <p className="flex-1 text-caption text-destructive">{connectionError}</p>
          <Button variant="destructive" size="xs" onClick={onReconnect}>
            Reconectar
          </Button>
        </div>
      )}

      {/* Pending image preview */}
      {pendingImage && (
        <div className="flex items-center gap-2 border-t border-border bg-muted/50 px-4 py-2">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={buildImageDataUrl(pendingImage, pendingImageMimeType)}
            alt="Preview"
            className="size-10 rounded-md object-cover"
          />
          <span className="flex-1 truncate text-caption text-muted-foreground">
            {pendingImageName ?? "imagem"}
          </span>
          <Button variant="ghost" size="icon-xs" onClick={clearPendingImage}>
            <X className="size-3" />
          </Button>
        </div>
      )}

      {/* Input */}
      <div className="border-t border-border px-4 py-3">
        <div className="flex items-end gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void handleImageSelect(file);
              event.target.value = "";
            }}
          />
          <Button
            variant="ghost"
            size="icon"
            onClick={() => fileInputRef.current?.click()}
            disabled={!isConnected}
          >
            <ImagePlus className="size-4" />
          </Button>
          <textarea
            ref={textareaRef}
            className="max-h-32 min-h-[2.5rem] flex-1 resize-none rounded-lg border border-input bg-transparent px-3 py-2 text-data outline-none transition-colors placeholder:text-muted-foreground focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 disabled:pointer-events-none disabled:cursor-not-allowed disabled:opacity-50 dark:bg-input/30"
            rows={1}
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                handleSend();
              }
            }}
            onPaste={(event) => {
              const items = event.clipboardData?.items;
              if (!items) return;
              for (const item of items) {
                if (item.type.startsWith("image/")) {
                  event.preventDefault();
                  const file = item.getAsFile();
                  if (file) void handleImageSelect(file);
                  return;
                }
              }
            }}
            placeholder={isConnected ? "Digite sua mensagem..." : "Aguardando conexao..."}
            disabled={!isConnected}
          />
          <Button
            size="icon"
            onClick={handleSend}
            disabled={!isConnected || (!input.trim() && !pendingImage)}
          >
            <Send className="size-4" />
          </Button>
        </div>
      </div>

      {/* Image lightbox */}
      <Dialog open={!!lightboxImage} onOpenChange={() => setLightboxImage(null)}>
        <DialogContent className="flex max-w-[90vw] items-center justify-center rounded-none bg-transparent p-0 ring-0 sm:max-w-[90vw] [&>button]:text-white">
          {lightboxImage && (
            <>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={buildImageDataUrl(lightboxImage.base64, lightboxImage.mimeType)}
                alt="Imagem ampliada"
                className="max-h-[85vh] w-auto rounded-lg object-contain"
              />
            </>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
