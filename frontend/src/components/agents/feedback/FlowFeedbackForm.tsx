"use client";

import { useCallback, useState } from "react";
import { Check, MessageSquare, Star, ThumbsDown, ThumbsUp } from "lucide-react";

import { apiRequest } from "@/lib/api-client";
import { cn } from "@/lib/utils";

export type FlowFeedback = {
  outcome: "hit" | "miss";
  rating: number;
  comment: string;
  submittedAt?: string | null;
};

type FlowFeedbackFormProps = {
  slug: string;
  resultId: string;
  existingFeedback?: FlowFeedback | null;
  onFeedbackSubmit?: (resultId: string, feedback: FlowFeedback) => void;
};

export function FlowFeedbackForm({ slug, resultId, existingFeedback, onFeedbackSubmit }: FlowFeedbackFormProps) {
  const [expanded, setExpanded] = useState(false);
  const [outcome, setOutcome] = useState<"hit" | "miss" | null>(existingFeedback?.outcome ?? null);
  const [rating, setRating] = useState(existingFeedback?.rating ?? 0);
  const [comment, setComment] = useState(existingFeedback?.comment ?? "");
  const [showComment, setShowComment] = useState(Boolean(existingFeedback?.comment));
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(Boolean(existingFeedback));
  const [hoverRating, setHoverRating] = useState(0);

  const canSubmit = outcome && rating > 0 && !isSubmitting;

  const handleSubmit = useCallback(async () => {
    if (!canSubmit) return;
    setIsSubmitting(true);
    try {
      await apiRequest(`/api/v1/agents/${slug}/results/${resultId}/feedback`, {
        method: "POST",
        body: { outcome, rating, comment },
      });
      setSubmitted(true);
      onFeedbackSubmit?.(resultId, { outcome, rating, comment });
    } catch {
      // silently ignore — feedback is non-critical
    } finally {
      setIsSubmitting(false);
    }
  }, [slug, resultId, outcome, rating, comment, canSubmit]);

  // --- Submitted: quiet confirmation ---
  if (submitted) {
    return (
      <div className="flex items-center gap-2 pt-3">
        <div className="h-px flex-1 bg-border/40" />
        <div className="flex items-center gap-1.5">
          <Check className="size-3 text-profit/70" />
          <span className="text-[11px] tracking-wide text-muted-foreground/60">
            {outcome === "hit" ? "Acertou" : "Errou"} · {rating}
            <Star className="mb-px ml-0.5 inline size-2.5 fill-muted-foreground/40 text-muted-foreground/40" />
          </span>
        </div>
        <div className="h-px flex-1 bg-border/40" />
      </div>
    );
  }

  // --- Collapsed: gentle invitation ---
  if (!expanded) {
    return (
      <div className="pt-3">
        <div className="h-px bg-border/30" />
        <button
          type="button"
          onClick={() => setExpanded(true)}
          className="group mt-3 flex w-full items-center justify-center gap-1.5 transition-opacity hover:opacity-100"
        >
          <span className="text-[11px] italic tracking-wide text-muted-foreground/50 transition-colors group-hover:text-muted-foreground/80">
            Gostaria de avaliar esta analise?
          </span>
        </button>
      </div>
    );
  }

  // --- Expanded: minimal inline controls ---
  const activeRating = hoverRating || rating;

  return (
    <div className="animate-in fade-in slide-in-from-bottom-2 pt-3 duration-300">
      <div className="h-px bg-border/30" />

      <div className="mt-3 space-y-3">
        {/* Outcome: ghost thumbs */}
        <div className="flex items-center justify-center gap-4">
          <button
            type="button"
            onClick={() => setOutcome("hit")}
            className={cn(
              "flex items-center gap-1.5 rounded-full px-3 py-1 text-[11px] transition-all",
              outcome === "hit"
                ? "bg-profit/10 text-profit"
                : "text-muted-foreground/40 hover:text-profit/70",
            )}
          >
            <ThumbsUp className={cn("size-3.5", outcome === "hit" && "fill-profit/20")} />
            Acertou
          </button>

          <div className="h-3 w-px bg-border/30" />

          <button
            type="button"
            onClick={() => setOutcome("miss")}
            className={cn(
              "flex items-center gap-1.5 rounded-full px-3 py-1 text-[11px] transition-all",
              outcome === "miss"
                ? "bg-loss/10 text-loss"
                : "text-muted-foreground/40 hover:text-loss/70",
            )}
          >
            <ThumbsDown className={cn("size-3.5", outcome === "miss" && "fill-loss/20")} />
            Errou
          </button>
        </div>

        {/* Stars: appear after outcome selection */}
        {outcome && (
          <div className="animate-in fade-in duration-200">
            <div className="flex items-center justify-center gap-0.5">
              {[1, 2, 3, 4, 5].map((value) => (
                <button
                  key={value}
                  type="button"
                  onClick={() => setRating(value)}
                  onMouseEnter={() => setHoverRating(value)}
                  onMouseLeave={() => setHoverRating(0)}
                  className="p-0.5 transition-transform hover:scale-125"
                >
                  <Star
                    className={cn(
                      "size-4 transition-colors",
                      value <= activeRating
                        ? "fill-caution/80 text-caution"
                        : "text-muted-foreground/20",
                    )}
                  />
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Comment toggle + textarea */}
        {outcome && rating > 0 && (
          <div className="animate-in fade-in duration-200">
            {!showComment ? (
              <div className="flex items-center justify-center">
                <button
                  type="button"
                  onClick={() => setShowComment(true)}
                  className="flex items-center gap-1 text-[11px] text-muted-foreground/40 transition-colors hover:text-muted-foreground/70"
                >
                  <MessageSquare className="size-3" />
                  Adicionar comentario
                </button>
              </div>
            ) : (
              <textarea
                className="w-full resize-none rounded-md border-0 bg-muted/30 px-3 py-2 text-[12px] text-foreground placeholder:text-muted-foreground/40 focus:outline-none focus:ring-1 focus:ring-ring/20"
                rows={2}
                maxLength={500}
                placeholder="O que achou desta analise..."
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                autoFocus
              />
            )}

            {/* Submit: subtle text button */}
            <div className="flex justify-center pt-1">
              <button
                type="button"
                disabled={!canSubmit}
                onClick={handleSubmit}
                className={cn(
                  "rounded-full px-4 py-1 text-[11px] font-medium tracking-wide transition-all",
                  canSubmit
                    ? "bg-foreground/5 text-foreground/70 hover:bg-foreground/10 hover:text-foreground"
                    : "text-muted-foreground/30",
                )}
              >
                {isSubmitting ? "Enviando..." : "Confirmar"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
