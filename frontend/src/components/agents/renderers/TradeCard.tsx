"use client";

import { useState } from "react";
import { ArrowDownCircle, ArrowUpCircle, MinusCircle, TrendingUp } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";

import { type FlowFeedback, FlowFeedbackForm } from "../feedback/FlowFeedbackForm";

type TradeDecision = "compra" | "venda" | "neutro" | "ficar_de_fora";

type TradeData = {
  decision: TradeDecision;
  probability: number;
  thesis: string;
  symbol?: string;
  identified_patterns?: string[];
};

type DecisionConfig = {
  label: string;
  color: string;
  bgColor: string;
  borderColor: string;
  Icon: typeof ArrowUpCircle;
};

const DECISION_CONFIG: Record<TradeDecision, DecisionConfig> = {
  compra: {
    label: "Compra",
    color: "text-profit",
    bgColor: "bg-profit/10",
    borderColor: "border-profit/30",
    Icon: ArrowUpCircle,
  },
  venda: {
    label: "Venda",
    color: "text-loss",
    bgColor: "bg-loss/10",
    borderColor: "border-loss/30",
    Icon: ArrowDownCircle,
  },
  neutro: {
    label: "Neutro",
    color: "text-caution",
    bgColor: "bg-caution/10",
    borderColor: "border-caution/30",
    Icon: MinusCircle,
  },
  ficar_de_fora: {
    label: "Ficar de Fora",
    color: "text-muted-foreground",
    bgColor: "bg-muted/50",
    borderColor: "border-muted-foreground/30",
    Icon: MinusCircle,
  },
};

function ConfidenceBar({ value, color }: { value: number; color: string }) {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div className="flex items-center gap-2">
      <div className="h-1.5 flex-1 rounded-full bg-muted">
        <div
          className={`h-full rounded-full transition-all ${color === "text-profit" ? "bg-profit" : color === "text-loss" ? "bg-loss" : color === "text-muted-foreground" ? "bg-muted-foreground" : "bg-caution"}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
      <span className={`font-mono text-caption font-semibold ${color}`}>{clamped}%</span>
    </div>
  );
}

export function TradeCard({
  data: raw,
  imageUrl,
  defaultOpen = false,
  onClose,
  resultId,
  slug,
  existingFeedback,
  onFeedbackSubmit,
}: {
  data: Record<string, unknown>;
  imageUrl?: string | null;
  defaultOpen?: boolean;
  onClose?: () => void;
  resultId?: string | null;
  slug?: string | null;
  existingFeedback?: FlowFeedback | null;
  onFeedbackSubmit?: (resultId: string, feedback: FlowFeedback) => void;
}) {
  const [open, setOpen] = useState(defaultOpen);

  function handleOpenChange(value: boolean) {
    setOpen(value);
    if (!value && onClose) onClose();
  }

  const data: TradeData = {
    decision: (typeof raw.decision === "string" ? raw.decision : "neutro") as TradeDecision,
    probability: typeof raw.probability === "number" ? raw.probability : 0,
    thesis: typeof raw.thesis === "string" ? raw.thesis : "",
    symbol: typeof raw.symbol === "string" ? raw.symbol : undefined,
    identified_patterns: Array.isArray(raw.identified_patterns)
      ? (raw.identified_patterns as string[])
      : undefined,
  };

  const decision = (data.decision || "neutro").toLowerCase() as TradeDecision;
  const config = DECISION_CONFIG[decision] ?? DECISION_CONFIG.neutro;
  const { Icon } = config;

  const shortThesis = data.thesis.length > 120 ? `${data.thesis.slice(0, 120)}...` : data.thesis;

  return (
    <>
      <button
        type="button"
        className={`group w-full cursor-pointer rounded-xl border ${config.borderColor} ${config.bgColor} p-3 text-left transition-all hover:ring-2 hover:ring-ring/30`}
        onClick={() => setOpen(true)}
      >
        <div className={imageUrl ? "flex flex-col gap-3 sm:flex-row" : ""}>
          {/* Image thumbnail */}
          {imageUrl && (
            <img
              src={imageUrl}
              alt="Grafico analisado"
              className="h-40 w-full shrink-0 rounded-lg border border-border object-cover sm:size-24 sm:h-24 sm:w-24"
            />
          )}

          <div className="min-w-0 flex-1">
            {/* Header */}
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Icon className={`size-5 ${config.color}`} />
                <span className={`text-data font-semibold ${config.color}`}>{config.label}</span>
                {data.symbol && (
                  <Badge variant="outline" className="font-mono text-[10px]">
                    {data.symbol}
                  </Badge>
                )}
              </div>
              <div className="flex items-center gap-1.5">
                <TrendingUp className="size-3 text-muted-foreground" />
                <span className={`font-mono text-caption font-semibold ${config.color}`}>
                  {data.probability}%
                </span>
              </div>
            </div>

            {/* Confidence bar */}
            <div className="mt-2.5">
              <ConfidenceBar value={data.probability} color={config.color} />
            </div>

            {/* Patterns */}
            {data.identified_patterns && data.identified_patterns.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {data.identified_patterns.map((pattern) => (
                  <Badge key={pattern} variant="outline" className="text-[10px] font-normal">
                    {pattern}
                  </Badge>
                ))}
              </div>
            )}

            {/* Short thesis */}
            <p className="mt-2 text-caption leading-relaxed text-muted-foreground">{shortThesis}</p>

            <p className="mt-2 text-[10px] text-muted-foreground/50 opacity-0 transition-opacity group-hover:opacity-100">
              Clique para ver detalhes
            </p>
          </div>
        </div>
      </button>

      {/* Expanded detail dialog */}
      <Dialog open={open} onOpenChange={handleOpenChange}>
        <DialogContent className={imageUrl ? "sm:max-w-3xl" : "sm:max-w-md"}>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Icon className={`size-5 ${config.color}`} />
              <span>Analise de Trade</span>
              {data.symbol && (
                <Badge variant="outline" className="font-mono">
                  {data.symbol}
                </Badge>
              )}
            </DialogTitle>
          </DialogHeader>

          <div className={imageUrl ? "flex flex-col gap-4 sm:flex-row sm:gap-5" : ""}>
            {/* Image panel */}
            {imageUrl && (
              <div className="shrink-0">
                <img
                  src={imageUrl}
                  alt="Grafico analisado"
                  className="max-h-60 w-full rounded-lg border border-border object-contain sm:max-h-80 sm:w-64"
                />
              </div>
            )}

            <div className="min-w-0 flex-1 space-y-4">
              {/* Decision + Confidence */}
              <div className={`rounded-lg border ${config.borderColor} ${config.bgColor} p-4`}>
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-caption text-muted-foreground">Decisao</p>
                    <p className={`text-h3 font-semibold ${config.color}`}>{config.label}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-caption text-muted-foreground">Confianca</p>
                    <p className={`font-mono text-h3 font-semibold ${config.color}`}>{data.probability}%</p>
                  </div>
                </div>
                <div className="mt-3">
                  <ConfidenceBar value={data.probability} color={config.color} />
                </div>
              </div>

              {/* Patterns */}
              {data.identified_patterns && data.identified_patterns.length > 0 && (
                <div>
                  <p className="mb-1.5 text-caption font-medium text-muted-foreground">Padroes identificados</p>
                  <div className="flex flex-wrap gap-1.5">
                    {data.identified_patterns.map((pattern) => (
                      <Badge key={pattern} variant="secondary" className="font-normal">
                        {pattern}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}

              {/* Thesis */}
              <div>
                <p className="mb-1.5 text-caption font-medium text-muted-foreground">Tese</p>
                <p className="text-data leading-relaxed text-foreground">{data.thesis}</p>
              </div>

              {/* Feedback */}
              {resultId && slug && (
                <FlowFeedbackForm
                  slug={slug}
                  resultId={resultId}
                  existingFeedback={existingFeedback}
                  onFeedbackSubmit={onFeedbackSubmit}
                />
              )}
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
}
