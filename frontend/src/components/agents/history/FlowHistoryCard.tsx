"use client";

import { ArrowDownCircle, ArrowUpCircle, Clock, MinusCircle, Star } from "lucide-react";

import { cn } from "@/lib/utils";

import type { FlowHistoryItem } from "./types";

function formatRelativeTime(dateStr: string): string {
  const now = Date.now();
  const date = new Date(dateStr).getTime();
  const diffMs = now - date;
  const diffMin = Math.floor(diffMs / 60000);
  if (diffMin < 1) return "agora";
  if (diffMin < 60) return `ha ${diffMin}min`;
  const diffHours = Math.floor(diffMin / 60);
  if (diffHours < 24) return `ha ${diffHours}h`;
  const diffDays = Math.floor(diffHours / 24);
  if (diffDays < 30) return `ha ${diffDays}d`;
  return new Date(dateStr).toLocaleDateString("pt-BR");
}

type DecisionInfo = {
  label: string;
  accent: string;
  bg: string;
  Icon: typeof ArrowUpCircle;
};

const DECISION_MAP: Record<string, DecisionInfo> = {
  compra: { label: "Compra", accent: "bg-profit", bg: "bg-profit/8", Icon: ArrowUpCircle },
  venda: { label: "Venda", accent: "bg-loss", bg: "bg-loss/8", Icon: ArrowDownCircle },
  neutro: { label: "Neutro", accent: "bg-caution", bg: "bg-caution/8", Icon: MinusCircle },
  ficar_de_fora: { label: "Fora", accent: "bg-muted-foreground", bg: "bg-muted/50", Icon: MinusCircle },
};

function parseDecision(data: unknown): DecisionInfo | null {
  if (!data || typeof data !== "object") return null;
  const d = data as Record<string, unknown>;
  // New contract: nested signal.decision
  if (d.signal && typeof d.signal === "object") {
    const sig = d.signal as Record<string, unknown>;
    if (typeof sig.decision === "string") return DECISION_MAP[sig.decision.toLowerCase()] ?? null;
  }
  // Legacy: flat decision
  if (typeof d.decision === "string") return DECISION_MAP[d.decision.toLowerCase()] ?? null;
  return null;
}

function parseProbability(data: unknown): number | null {
  if (!data || typeof data !== "object") return null;
  const d = data as Record<string, unknown>;
  // New contract: signal.confidence
  if (d.signal && typeof d.signal === "object") {
    const sig = d.signal as Record<string, unknown>;
    if (typeof sig.confidence === "number") return sig.confidence;
  }
  // Legacy: flat probability
  if (typeof d.probability === "number") return d.probability;
  return null;
}

function parseSymbol(data: unknown): string | null {
  if (!data || typeof data !== "object") return null;
  const d = data as Record<string, unknown>;
  // New contract: market.symbol
  if (d.market && typeof d.market === "object") {
    const mkt = d.market as Record<string, unknown>;
    if (typeof mkt.symbol === "string" && mkt.symbol) return mkt.symbol;
  }
  // Legacy: flat symbol
  if (typeof d.symbol === "string" && d.symbol) return d.symbol;
  return null;
}

type FlowHistoryCardProps = {
  item: FlowHistoryItem;
  isSelected: boolean;
  agentColor: string;
  onClick: () => void;
};

export function FlowHistoryCard({ item, isSelected, agentColor, onClick }: FlowHistoryCardProps) {
  const decision = parseDecision(item.resultData);
  const probability = parseProbability(item.resultData);
  const symbol = parseSymbol(item.resultData);
  const hasImage = Boolean(item.imageUrl);
  const accentBar = decision?.accent ?? agentColor.replace("text-", "bg-");

  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "group relative flex w-full items-center gap-3 rounded-lg border px-3 py-2.5 text-left transition-all",
        isSelected
          ? "border-foreground/20 bg-muted/60 shadow-sm"
          : "border-border/60 bg-card hover:border-foreground/15 hover:bg-muted/30",
      )}
    >
      {/* Left accent bar */}
      <div className={cn("absolute left-0 top-2 h-[calc(100%-16px)] w-[3px] rounded-full", accentBar)} />

      {/* Feedback indicator — top-right outline star */}
      {item.feedback && (
        <span className="absolute right-1.5 top-1.5" title={item.feedback.outcome === "hit" ? "Acertou" : "Errou"}>
          <Star
            className={cn(
              "size-2.5",
              item.feedback.outcome === "hit" ? "text-profit/35" : "text-loss/35",
            )}
          />
        </span>
      )}

      {/* Image thumbnail or icon placeholder */}
      <div className="ml-2 shrink-0">
        {hasImage ? (
          <img
            src={item.imageUrl!}
            alt=""
            className="size-10 rounded border border-border/50 object-cover"
          />
        ) : (
          <div className="flex size-10 items-center justify-center rounded border border-border/50 bg-muted/50">
            <Clock className="size-4 text-muted-foreground/60" />
          </div>
        )}
      </div>

      {/* Content */}
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          {decision ? (
            <>
              <decision.Icon className={cn("size-3.5 shrink-0", decision.accent.replace("bg-", "text-"))} />
              <span className="text-data font-medium">{decision.label}</span>
              {symbol && (
                <span className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                  {symbol}
                </span>
              )}
            </>
          ) : (
            <span className="truncate text-data text-muted-foreground">
              {item.input || "Analise"}
            </span>
          )}
        </div>
        <p className="mt-0.5 text-[11px] tabular-nums text-muted-foreground/70">
          {item.createdAt ? formatRelativeTime(item.createdAt) : ""}
          {item.durationMs ? ` · ${(item.durationMs / 1000).toFixed(1)}s` : ""}
        </p>
      </div>

      {/* Probability badge */}
      {probability !== null && (
        <div
          className={cn(
            "shrink-0 rounded-md px-2 py-0.5 font-mono text-[11px] font-semibold",
            decision?.bg ?? "bg-muted",
            decision?.accent.replace("bg-", "text-") ?? "text-muted-foreground",
          )}
        >
          {probability}%
        </div>
      )}

    </button>
  );
}
