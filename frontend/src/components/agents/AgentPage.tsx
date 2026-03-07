import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

import type { AgentDetail } from "./types";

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
    <section className="space-y-4">
      <header>
        <h1 className="text-2xl font-bold">{agent.name}</h1>
        <p className="text-sm text-muted-foreground">{agent.description}</p>
      </header>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Detalhes do agente</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <p><strong>Tipo:</strong> {agent.type || "-"}</p>
          <p><strong>Mercados:</strong> {agent.markets.join(", ") || "-"}</p>
          <p><strong>Status:</strong> {agent.status}</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Configuracoes</CardTitle>
        </CardHeader>
        <CardContent>
          <pre className="overflow-auto rounded-md bg-muted p-3 text-xs">{JSON.stringify(agent.config, null, 2)}</pre>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Interacao e feedback</CardTitle>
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
              <p className="text-sm font-medium">Feedback da recomendacao</p>
              {!recommendationId ? (
                <p className="text-xs text-muted-foreground">
                  Feedback disponivel quando existir uma recomendacao valida.
                </p>
              ) : null}
              <div className="flex flex-col gap-2 sm:flex-row">
                <label className="text-xs text-muted-foreground">
                  Nota
                  <select
                    className="ml-2 rounded border bg-background px-2 py-1 text-sm"
                    value={feedbackRating}
                    onChange={(event) => onFeedbackRatingChange?.(Number(event.target.value))}
                    disabled={!recommendationId || isSubmittingFeedback}
                  >
                    <option value={1}>1</option>
                    <option value={2}>2</option>
                    <option value={3}>3</option>
                    <option value={4}>4</option>
                    <option value={5}>5</option>
                  </select>
                </label>
              </div>
              <textarea
                className="w-full rounded border bg-background p-2 text-sm"
                rows={3}
                value={feedbackComment}
                onChange={(event) => onFeedbackCommentChange?.(event.target.value)}
                placeholder="Comente sobre a recomendacao"
                disabled={!recommendationId || isSubmittingFeedback}
              />
              <button
                type="button"
                onClick={onSubmitFeedback}
                className="inline-flex rounded-md border px-3 py-1 text-sm font-medium hover:bg-muted disabled:opacity-60"
                disabled={!recommendationId || !onSubmitFeedback || isSubmittingFeedback}
              >
                {isSubmittingFeedback ? "Enviando..." : "Enviar feedback"}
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
