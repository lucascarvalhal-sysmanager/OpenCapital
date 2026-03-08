import { AlertCircle, Bot, MessageSquare, Plus, ThumbsDown, ThumbsUp, Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";

import { AgentChat } from "./AgentChat";
import type { AgentDetail, AgentStreamEvent } from "./types";

type AgentPageProps = {
  agent: AgentDetail | null;
  isLoading: boolean;
  error: string | null;
  recommendationId?: string | null;
  feedbackRating?: number;
  feedbackComment?: string;
  onFeedbackRatingChange?: (value: number) => void;
  onFeedbackCommentChange?: (value: string) => void;
  onSubmitFeedback?: () => void;
  isSubmittingFeedback?: boolean;
  feedbackSuccessMessage?: string | null;
  feedbackErrorMessage?: string | null;
  streamEvents?: AgentStreamEvent[];
  streamStatus?: "idle" | "connecting" | "open" | "reconnecting" | "closed" | "error";
  streamError?: string | null;
  onStreamReconnect?: () => void;
  onSendStreamMessage?: (input: string, imageBase64?: string | null) => void;
  chatKey?: string;
  sessions?: Array<{ session_id: string; name: string }>;
  activeSessionId?: string | null;
  onSelectSession?: (sessionId: string) => void;
  onCreateSession?: () => void;
  onDeleteSession?: (sessionId: string) => void;
  showSessionsSidebar?: boolean;
};

export function AgentPage({
  agent,
  isLoading,
  error,
  recommendationId = null,
  feedbackRating = 5,
  feedbackComment = "",
  onFeedbackRatingChange,
  onFeedbackCommentChange,
  onSubmitFeedback,
  isSubmittingFeedback = false,
  feedbackSuccessMessage = null,
  feedbackErrorMessage = null,
  streamEvents = [],
  streamStatus = "idle",
  streamError = null,
  onStreamReconnect,
  onSendStreamMessage,
  chatKey,
  sessions = [],
  activeSessionId = null,
  onSelectSession,
  onCreateSession,
  onDeleteSession,
  showSessionsSidebar = true,
}: AgentPageProps) {
  if (isLoading) {
    return (
      <div className="space-y-4">
        <div className="flex items-center gap-3">
          <Skeleton className="size-10 rounded-xl" />
          <div className="space-y-2">
            <Skeleton className="h-5 w-48" />
            <Skeleton className="h-3 w-72" />
          </div>
        </div>
        <Skeleton className="h-[70vh] w-full rounded-2xl" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <div className="mb-3 flex size-12 items-center justify-center rounded-2xl bg-destructive/10">
          <AlertCircle className="size-6 text-destructive" />
        </div>
        <p className="text-data font-medium text-foreground">Erro ao carregar agente</p>
        <p className="mt-1 text-caption text-muted-foreground">{error}</p>
      </div>
    );
  }

  if (!agent) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <div className="mb-3 flex size-12 items-center justify-center rounded-2xl bg-muted">
          <Bot className="size-6 text-muted-foreground" />
        </div>
        <p className="text-data font-medium text-foreground">Agente nao encontrado</p>
        <p className="mt-1 text-caption text-muted-foreground">Verifique se o identificador esta correto.</p>
      </div>
    );
  }

  const hasFeedback = Boolean(recommendationId && onSubmitFeedback);

  return (
    <section className="flex h-[calc(100vh-5rem)] gap-4">
      {/* Sessions sidebar */}
      {showSessionsSidebar && (
        <aside className="flex w-72 shrink-0 flex-col rounded-2xl border border-border bg-background shadow-sm">
          <div className="flex items-center justify-between border-b border-border px-4 py-3">
            <h2 className="text-data font-semibold">Sessoes</h2>
            <Button
              variant="outline"
              size="icon-xs"
              onClick={onCreateSession}
              disabled={!onCreateSession}
              title="Nova sessao"
            >
              <Plus className="size-3.5" />
            </Button>
          </div>
          <ScrollArea className="flex-1">
            <div className="flex flex-col gap-1 p-2">
              {sessions.map((session) => {
                const isActive = session.session_id === activeSessionId;
                return (
                  <div
                    key={session.session_id}
                    className={`group flex items-center gap-2 rounded-lg px-3 py-2 text-left transition-colors ${
                      isActive
                        ? "bg-primary/10 text-primary"
                        : "hover:bg-muted/60 text-foreground"
                    }`}
                  >
                    <button
                      type="button"
                      className="flex min-w-0 flex-1 items-center gap-2"
                      onClick={() => onSelectSession?.(session.session_id)}
                    >
                      <MessageSquare className={`size-4 shrink-0 ${isActive ? "text-primary" : "text-muted-foreground"}`} />
                      <span className="truncate text-data" title={session.name}>
                        {session.name}
                      </span>
                    </button>
                    <Button
                      variant="ghost"
                      size="icon-xs"
                      className="shrink-0 opacity-0 transition-opacity group-hover:opacity-100"
                      onClick={() => onDeleteSession?.(session.session_id)}
                      disabled={!onDeleteSession}
                      title="Apagar sessao"
                    >
                      <Trash2 className="size-3.5" />
                    </Button>
                  </div>
                );
              })}
            </div>
          </ScrollArea>
        </aside>
      )}

      {/* Main content */}
      <div className="flex min-w-0 flex-1 flex-col gap-4">
        {/* Header */}
        <header className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex size-10 items-center justify-center rounded-xl bg-primary/10">
              <Bot className="size-5 text-primary" />
            </div>
            <div>
              <h1 className="text-h3">{agent.name}</h1>
              <p className="mt-0.5 max-w-lg text-caption text-muted-foreground">{agent.description}</p>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {agent.markets.map((market) => (
              <Badge key={market} variant="outline">
                {market}
              </Badge>
            ))}
            <Badge variant={agent.status === "active" ? "default" : "secondary"}>
              {agent.status === "active" ? "Ativo" : "Inativo"}
            </Badge>
          </div>
        </header>

        {/* Chat area */}
        <div className="min-h-0 flex-1 overflow-hidden rounded-2xl border border-border bg-background shadow-sm">
          <AgentChat
            key={chatKey ?? "agent-chat"}
            events={streamEvents}
            connectionStatus={streamStatus}
            connectionError={streamError}
            onReconnect={() => onStreamReconnect?.()}
            onSendMessage={(input, imageBase64) => onSendStreamMessage?.(input, imageBase64)}
            agentName={agent.name}
          />
        </div>

        {/* Feedback bar */}
        {hasFeedback && (
          <div className="flex items-center gap-3 rounded-xl border border-border bg-muted/50 px-4 py-2.5">
            <span className="text-caption text-muted-foreground">Essa resposta foi util?</span>
            <div className="flex items-center gap-1">
              <Button
                variant={feedbackRating === 5 ? "default" : "ghost"}
                size="icon-xs"
                onClick={() => {
                  onFeedbackRatingChange?.(5);
                  onSubmitFeedback?.();
                }}
                disabled={isSubmittingFeedback}
              >
                <ThumbsUp className="size-3.5" />
              </Button>
              <Button
                variant={feedbackRating === 2 ? "destructive" : "ghost"}
                size="icon-xs"
                onClick={() => {
                  onFeedbackRatingChange?.(2);
                  onSubmitFeedback?.();
                }}
                disabled={isSubmittingFeedback}
              >
                <ThumbsDown className="size-3.5" />
              </Button>
            </div>
            <div className="mx-1 h-4 w-px bg-border" />
            <Input
              className="h-7 max-w-xs flex-1 text-caption"
              value={feedbackComment}
              onChange={(event) => onFeedbackCommentChange?.(event.target.value)}
              placeholder="Comentario opcional..."
              disabled={isSubmittingFeedback}
            />
            <Button
              variant="outline"
              size="xs"
              onClick={onSubmitFeedback}
              disabled={isSubmittingFeedback}
            >
              {isSubmittingFeedback ? "Enviando..." : "Enviar"}
            </Button>
            {feedbackSuccessMessage && (
              <span className="text-caption text-gain">{feedbackSuccessMessage}</span>
            )}
            {feedbackErrorMessage && (
              <span className="text-caption text-loss">{feedbackErrorMessage}</span>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
