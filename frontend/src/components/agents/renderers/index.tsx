import { TradeCard } from "./TradeCard";

function JsonFallback({ data }: { data: unknown }) {
  return (
    <pre className="overflow-x-auto whitespace-pre-wrap text-caption text-muted-foreground">
      {JSON.stringify(data, null, 2)}
    </pre>
  );
}

export function StructuredResult({
  kind,
  data,
  rendererKey,
}: {
  kind: string;
  data: unknown;
  rendererKey?: string | null;
}) {
  if (kind !== "structured_json" || !data || typeof data !== "object") {
    return <JsonFallback data={data} />;
  }

  if (rendererKey === "trade_card") {
    return <TradeCard data={data as Record<string, unknown>} />;
  }

  return <JsonFallback data={data} />;
}
