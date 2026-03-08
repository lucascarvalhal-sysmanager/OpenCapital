import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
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
  onSendStreamMessage?: (input: string) => void;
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
}: AgentPageProps) {
  const showRetryEngineCheck = Boolean(onRetryEngineCheck) && (isEngineUnavailable || isCheckingEngine);

  if (isLoading) {
    return (
      <div className="space-y-3">
        <Skeleton className="h-10 w-60" />
        <Skeleton className="h-28 w-full" />
      </div>
    );
  }

  if (error) {
    return <p className="text-sm text-loss">{error}</p>;
  }

  if (!agent) {
    return <p className="text-sm text-muted-foreground">Agente nao encontrado</p>;
  }

  return (
    <section className="space-y-5">
      <header className="space-y-2">
        <p className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Sala do Agente</p>
        <h1 className="text-3xl font-bold leading-tight">{agent.name}</h1>
        <p className="max-w-3xl text-sm text-muted-foreground">{agent.description}</p>
      </header>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Interação em Tempo Real</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {isEngineUnavailable ? (
              <p className="text-sm text-loss">Agente temporariamente indisponivel</p>
            ) : (
              <p className="text-sm text-muted-foreground">
                Este espaco sera usado para interacao em tempo real quando os agentes estiverem operacionais.
              </p>
            )}
            {showRetryEngineCheck ? (
              <button
                type="button"
                onClick={onRetryEngineCheck}
                className="inline-flex rounded-md border px-3 py-1 text-sm font-medium hover:bg-muted disabled:opacity-60"
                disabled={isCheckingEngine}
              >
                {isCheckingEngine ? "Verificando..." : "Tentar novamente"}
              </button>
            ) : null}

            <div className="space-y-2 border-t pt-3">
              <AgentChat
                events={streamEvents}
                connectionStatus={streamStatus}
                connectionError={streamError}
                onReconnect={() => onStreamReconnect?.()}
                onSendMessage={(input) => onSendStreamMessage?.(input)}
              />
            </div>

            <div className="flex flex-wrap items-center gap-2 border-t pt-3">
              <span className="text-xs text-muted-foreground">Essa resposta foi útil?</span>
              <button
                type="button"
                onClick={() => {
                  onFeedbackRatingChange?.(5);
                  onSubmitFeedback?.();
                }}
                className="rounded-full border px-3 py-1 text-xs hover:bg-muted disabled:opacity-60"
                disabled={!recommendationId || !onSubmitFeedback || isSubmittingFeedback}
              >
                Sim
              </button>
              <button
                type="button"
                onClick={() => {
                  onFeedbackRatingChange?.(2);
                  onSubmitFeedback?.();
                }}
                className="rounded-full border px-3 py-1 text-xs hover:bg-muted disabled:opacity-60"
                disabled={!recommendationId || !onSubmitFeedback || isSubmittingFeedback}
              >
                Não
              </button>
              <input
                className="min-w-56 flex-1 rounded-full border bg-background px-3 py-1 text-xs"
                value={feedbackComment}
                onChange={(event) => onFeedbackCommentChange?.(event.target.value)}
                placeholder="Comentário opcional"
                disabled={!recommendationId || isSubmittingFeedback}
              />
              <button
                type="button"
                onClick={onSubmitFeedback}
                className="rounded-full border px-3 py-1 text-xs hover:bg-muted disabled:opacity-60"
                disabled={!recommendationId || !onSubmitFeedback || isSubmittingFeedback}
              >
                {isSubmittingFeedback ? "Enviando..." : "Enviar"}
              </button>
              {feedbackSuccessMessage ? <p className="text-xs text-gain">{feedbackSuccessMessage}</p> : null}
              {feedbackErrorMessage ? <p className="text-xs text-loss">{feedbackErrorMessage}</p> : null}
            </div>
          </div>
        </CardContent>
      </Card>
    </section>
  );
}
