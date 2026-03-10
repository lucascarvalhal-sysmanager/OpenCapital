import type { FlowFeedback } from "../feedback/FlowFeedbackForm";
import { TradeCard } from "./TradeCard";

function JsonFallback({ data }: { data: unknown }) {
  return (
    <pre className="overflow-x-auto whitespace-pre-wrap text-caption text-muted-foreground">
      {JSON.stringify(data, null, 2)}
    </pre>
  );
}

function looksLikeTradeData(data: unknown): boolean {
  if (!data || typeof data !== "object") return false;
  const d = data as Record<string, unknown>;
  // New contract: nested signal object
  if ("signal" in d && typeof d.signal === "object") return true;
  // Legacy: flat fields
  return "decision" in d && "probability" in d && "thesis" in d;
}

export function StructuredResult({
  kind,
  data,
  rendererKey,
  imageUrl,
  defaultOpen,
  onClose,
  resultId,
  slug,
  existingFeedback,
  onFeedbackSubmit,
}: {
  kind: string;
  data: unknown;
  rendererKey?: string | null;
  imageUrl?: string | null;
  defaultOpen?: boolean;
  onClose?: () => void;
  resultId?: string | null;
  slug?: string | null;
  existingFeedback?: FlowFeedback | null;
  onFeedbackSubmit?: (resultId: string, feedback: FlowFeedback) => void;
}) {
  if (kind !== "structured_json" || !data || typeof data !== "object") {
    return <JsonFallback data={data} />;
  }

  if (rendererKey === "trade_card" || looksLikeTradeData(data)) {
    return (
      <TradeCard
        data={data as Record<string, unknown>}
        imageUrl={imageUrl}
        defaultOpen={defaultOpen}
        onClose={onClose}
        resultId={resultId}
        slug={slug}
        existingFeedback={existingFeedback}
        onFeedbackSubmit={onFeedbackSubmit}
      />
    );
  }

  return <JsonFallback data={data} />;
}
