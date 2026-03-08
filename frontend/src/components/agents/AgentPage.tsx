import { AlertCircle, Bot, Plus, RefreshCw, ThumbsDown, ThumbsUp, Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";

import { AgentChat } from "./AgentChat";
import type { AgentDetail, AgentStreamEvent } from "./types";

type AgentPageProps = {
  agent: AgentDetail | null;
  isLoading: boolean;
  error: string | null;
  isEngineUnavailable?: boolean;
  recommendationId?: string | null;
  feedbackRating?: number;
  feedbackComment?: string;
  onFeedbackRatingChange?: (value: number) => void;
  onFeedbackCommentChange?: (value: string) => void;
  onSubmitFeedback?: () => void;
  isSubmittingFeedback?: boolean;
  feedbackSuccessMessage?: string | null;
  feedbackErrorMessage?: string | null;
  onRetryEngineCheck?: () => void;
  isCheckingEngine?: boolean;
  streamEvents?: AgentStreamEvent[];
  streamStatus?: "idle" | "connecting" | "open" | "reconnecting" | "closed" | "error";
  streamError?: string | null;
  onStreamReconnect?: () => void;
  onSendStreamMessage?: (input: string, imageBase64?: string | null) => void;
  chatKey?: string;
  sessions?: Array<{ session_id: string; name: string; conversation_purpose?: string | null }>;
  activeSessionId?: string | null;
  onSelectSession?: (sessionId: string) => void;
  onCreateSession?: () => void;
  onDeleteSession?: (sessionId: string) => void;
};

export function AgentPage({
  agent,
  isLoading,
  error,
  isEngineUnavailable = false,
  recommendationId = null,
  feedbackRating = 5,
  feedbackComment = "",
  onFeedbackRatingChange,
  onFeedbackCommentChange,
  onSubmitFeedback,
  isSubmittingFeedback = false,
  feedbackSuccessMessage = null,
  feedbackErrorMessage = null,
  onRetryEngineCheck,
  isCheckingEngine = false,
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
}: AgentPageProps) {
  const showRetryEngineCheck = Boolean(onRetryEngineCheck) && (isEngineUnavailable || isCheckingEngine);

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
        <p className="text-sm font-medium text-foreground">Erro ao carregar agente</p>
        <p className="mt-1 text-xs text-muted-foreground">{error}</p>
      </div>
    );
  }

  if (!agent) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <div className="mb-3 flex size-12 items-center justify-center rounded-2xl bg-muted">
          <Bot className="size-6 text-muted-foreground" />
        </div>
        <p className="text-sm font-medium text-foreground">Agente nao encontrado</p>
        <p className="mt-1 text-xs text-muted-foreground">Verifique se o identificador esta correto.</p>
      </div>
    );
  }

  const hasFeedback = Boolean(recommendationId && onSubmitFeedback);

  return (
    <section className="flex h-[calc(100vh-5rem)] flex-col gap-4">
      {/* Header */}
      <header className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="flex size-10 items-center justify-center rounded-xl bg-primary/10">
            <Bot className="size-5 text-primary" />
          </div>
          <div>
            <h1 className="text-lg font-semibold leading-tight">{agent.name}</h1>
            <p className="mt-0.5 max-w-lg text-xs text-muted-foreground">{agent.description}</p>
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

      {/* Engine unavailable banner */}
      {isEngineUnavailable && (
        <div className="flex items-center gap-3 rounded-xl border border-caution/20 bg-caution/5 px-4 py-3">
          <AlertCircle className="size-4 shrink-0 text-caution" />
          <p className="flex-1 text-sm text-caution">
            O motor do agente esta temporariamente indisponivel.
          </p>
          {showRetryEngineCheck && (
            <Button
              variant="outline"
              size="sm"
              onClick={onRetryEngineCheck}
              disabled={isCheckingEngine}
            >
              <RefreshCw className={`size-3.5 ${isCheckingEngine ? "animate-spin" : ""}`} />
              {isCheckingEngine ? "Verificando..." : "Tentar novamente"}
            </Button>
          )}
        </div>
      )}

      {/* Chat area */}
      <div className="flex items-center gap-2 overflow-x-auto rounded-xl border border-border bg-muted/30 px-3 py-2">
        <Button
          variant="outline"
          size="sm"
          onClick={onCreateSession}
          disabled={!onCreateSession}
        >
          <Plus className="size-3.5" />
          Nova sessao
        </Button>
        {sessions.map((session) => {
          const isActive = session.session_id === activeSessionId;
          return (
            <div key={session.session_id} className="flex items-center gap-1">
              <Button
                variant={isActive ? "default" : "outline"}
                size="sm"
                onClick={() => onSelectSession?.(session.session_id)}
                className="max-w-xs truncate"
                title={session.name}
              >
                {session.name}
              </Button>
              <Button
                variant="ghost"
                size="icon-xs"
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
          <span className="text-xs font-medium text-muted-foreground">Essa resposta foi util?</span>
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
            className="h-7 max-w-xs flex-1 text-xs"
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
            <span className="text-xs text-gain">{feedbackSuccessMessage}</span>
          )}
          {feedbackErrorMessage && (
            <span className="text-xs text-loss">{feedbackErrorMessage}</span>
          )}
        </div>
      )}
    </section>
  );
}
