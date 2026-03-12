"use client";

import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { AlertCircle, Loader2, Send } from "lucide-react";

import { ChatMarkdown } from "@/components/agents/ChatMarkdown";
import { apiRequest } from "@/lib/api-client";
import { useProfile } from "@/hooks/use-profile";
import type { ArticleDetail } from "@/hooks/use-article";

/* ─── Types ─── */

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

type AgentSummary = {
  id: string;
  slug: string;
};

type AgentsPayload = {
  agents?: AgentSummary[];
};

type InvokeResult = {
  result?: {
    kind: string;
    data?: unknown;
  };
};

type ArticleChatProps = {
  article: ArticleDetail;
  onFirstMessage?: () => void;
};

const AGENT_SLUG = "klarifeed-assistant";

const SUGGESTIONS = [
  "Qual o impacto para investidores?",
  "Resuma os pontos principais",
  "Como isso pode afetar o mercado?",
];

/* ─── Helpers ─── */

function buildNewsMetadata(article: ArticleDetail): Record<string, unknown> {
  const content = article.paragraphs.map((p) => p.text).join("\n\n");
  const references = article.title_references.map((r) => ({
    source_name: r.source_name,
    source_news_title: r.source_news_title,
  }));

  return {
    title: article.title,
    macrotheme: article.macrotheme,
    theme: article.theme,
    content,
    references,
  };
}

function buildInput(question: string, history: ChatMessage[]): string {
  const parts: string[] = [];

  if (history.length > 0) {
    const historyText = history
      .map(
        (m) =>
          `${m.role === "user" ? "Usuario" : "Assistente"}: ${m.content}`,
      )
      .join("\n");
    parts.push(`[CONVERSATION_HISTORY]\n${historyText}\n[/CONVERSATION_HISTORY]`);
  }

  parts.push(question);
  return parts.join("\n\n");
}

/* ─── Component ─── */

export function ArticleChat({ article, onFirstMessage }: ArticleChatProps) {
  const [agentId, setAgentId] = useState<string | null>(null);
  const [agentLoading, setAgentLoading] = useState(true);
  const [agentError, setAgentError] = useState(false);

  const { data: profile } = useProfile();
  const displayName = profile?.userName ?? "Voce";

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const newsMetaRef = useRef(buildNewsMetadata(article));
  const sessionIdRef = useRef(crypto.randomUUID());
  const firstMessageFired = useRef(false);

  // Resolve agent ID on mount
  useEffect(() => {
    let cancelled = false;

    async function resolveAgent() {
      try {
        const payload = await apiRequest<AgentsPayload>("/api/v1/agents");
        if (cancelled) return;
        const found = payload.agents?.find((a) => a.slug === AGENT_SLUG);
        if (found) {
          setAgentId(found.id);
        } else {
          setAgentError(true);
        }
      } catch {
        if (!cancelled) setAgentError(true);
      } finally {
        if (!cancelled) setAgentLoading(false);
      }
    }

    void resolveAgent();
    return () => {
      cancelled = true;
    };
  }, []);

  // Auto-scroll to latest message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const submitQuestion = useCallback(
    async (question: string) => {
      if (!question || !agentId || isLoading) return;

      // Signal parent to collapse article on first message
      if (!firstMessageFired.current) {
        firstMessageFired.current = true;
        onFirstMessage?.();
      }

      setInput("");
      setError(null);

      const userMsg: ChatMessage = { role: "user", content: question };
      setMessages((prev) => [...prev, userMsg]);
      setIsLoading(true);

      try {
        const fullInput = buildInput(question, messages);

        const response = await apiRequest<InvokeResult>(
          `/api/v1/agents/${agentId}/invoke`,
          {
            method: "POST",
            body: {
              input: fullInput,
              session_id: sessionIdRef.current,
              metadata: { news: newsMetaRef.current },
            },
          },
        );

        const resultData = response.result?.data;
        const content =
          typeof resultData === "string"
            ? resultData
            : JSON.stringify(resultData ?? "Sem resposta do agente.");

        setMessages((prev) => [
          ...prev,
          { role: "assistant", content },
        ]);
      } catch (err) {
        const msg =
          err instanceof Error
            ? err.message
            : "Erro ao consultar o agente. Tente novamente.";
        setError(msg);
      } finally {
        setIsLoading(false);
        inputRef.current?.focus();
      }
    },
    [agentId, isLoading, messages, onFirstMessage],
  );

  const handleSubmit = useCallback(
    (e: FormEvent) => {
      e.preventDefault();
      void submitQuestion(input.trim());
    },
    [input, submitQuestion],
  );

  // Don't render if agent not available
  if (agentLoading) {
    return (
      <div className="flex items-center gap-2 py-6">
        <Loader2 className="size-3.5 animate-spin text-muted-foreground/30" />
        <span className="text-[13px] text-muted-foreground/30">
          Carregando assistente...
        </span>
      </div>
    );
  }

  if (agentError) return null;

  return (
    <div>
      {/* ─── Conversation ─── */}
      {messages.length > 0 && (
        <div className="mb-8 space-y-6">
          {messages.map((msg, i) =>
            msg.role === "user" ? (
              <div key={i} className="flex flex-col items-end">
                <span className="mb-1 text-[11px] font-medium text-muted-foreground/35">
                  {displayName}
                </span>
                <div className="max-w-[85%] rounded-2xl rounded-tr-sm bg-primary/15 px-4 py-2.5 shadow-sm shadow-primary/5 ring-1 ring-primary/10">
                  <p className="text-[14px] leading-relaxed text-foreground">
                    {msg.content}
                  </p>
                </div>
              </div>
            ) : (
              <div key={i} className="flex flex-col items-start">
                <span className="mb-1 text-[11px] font-medium text-primary/50">
                  Klarifeed
                </span>
                <div className="max-w-[90%] rounded-2xl rounded-tl-sm bg-muted/20 px-4 py-3">
                  <div className="text-[14px] leading-[1.7] text-foreground/80">
                    <ChatMarkdown>{msg.content}</ChatMarkdown>
                  </div>
                </div>
              </div>
            ),
          )}

          {/* Loading indicator */}
          {isLoading && (
            <div className="flex flex-col items-start">
              <span className="mb-1 text-[11px] font-medium text-primary/50">
                Klarifeed
              </span>
              <div className="flex items-center gap-2 rounded-2xl rounded-tl-sm bg-muted/20 px-4 py-3">
                <div className="flex gap-1">
                  <span className="size-1.5 animate-pulse rounded-full bg-primary/40" />
                  <span
                    className="size-1.5 animate-pulse rounded-full bg-primary/40"
                    style={{ animationDelay: "150ms" }}
                  />
                  <span
                    className="size-1.5 animate-pulse rounded-full bg-primary/40"
                    style={{ animationDelay: "300ms" }}
                  />
                </div>
                <span className="text-[13px] text-muted-foreground/35">
                  Analisando...
                </span>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      )}

      {/* ─── Error ─── */}
      {error && (
        <div className="mb-4 flex items-center gap-2 rounded-lg bg-destructive/5 px-3 py-2">
          <AlertCircle className="size-3.5 shrink-0 text-destructive/50" />
          <span className="text-[12px] text-destructive/60">{error}</span>
        </div>
      )}

      {/* ─── Input area ─── */}
      <div className="border-t border-border/15 pt-5">
        <form onSubmit={handleSubmit}>
          <div className="flex items-end gap-0 rounded-xl border border-border/20 bg-muted/10 transition-colors focus-within:border-primary/20 focus-within:bg-muted/15">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  void submitQuestion(input.trim());
                }
              }}
              placeholder="Pergunte sobre esta noticia..."
              disabled={isLoading}
              rows={1}
              className="min-h-[44px] max-h-[120px] flex-1 resize-none bg-transparent px-4 py-3 text-[14px] text-foreground placeholder:text-muted-foreground/30 outline-none disabled:opacity-40"
            />
            <button
              type="submit"
              disabled={isLoading || !input.trim()}
              className="flex size-[44px] shrink-0 items-center justify-center text-primary/40 transition-colors hover:text-primary/70 disabled:opacity-20"
            >
              <Send className="size-4" />
            </button>
          </div>
        </form>

        {/* Suggestions — only when no messages yet */}
        {messages.length === 0 && (
          <div className="mt-3 flex flex-wrap gap-x-3 gap-y-1.5">
            {SUGGESTIONS.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => void submitQuestion(suggestion)}
                disabled={isLoading}
                className="text-[12px] text-muted-foreground/30 transition-colors hover:text-primary/60 disabled:opacity-40"
              >
                {suggestion}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
