"use client";

import { useState } from "react";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  BarChart3,
  ChevronRight,
  Copy,
  Check,
  Crosshair,
  Layers,
  MinusCircle,
  ShieldAlert,
  TrendingDown,
  TrendingUp,
  Zap,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { cn } from "@/lib/utils";

import { type FlowFeedback, FlowFeedbackForm } from "../feedback/FlowFeedbackForm";

/* ═══════════════════════════════════════════════════════════════
   Types (new contract)
   ═══════════════════════════════════════════════════════════════ */

type TradeDecision = "compra" | "venda" | "neutro" | "ficar_de_fora";

type TargetLevel = {
  label: string;
  price: number | string;
  probability: number;
  risk_reward: string;
};

type TradeSignal = {
  decision: TradeDecision;
  confidence: number;
  technical_score?: number;
  confluence?: string;
};

type TradeMarket = {
  symbol?: string;
  timeframe?: string;
  trend?: string;
};

type TradeAnalysis = {
  patterns?: string[];
  context?: string;
  main_reason?: string;
};

type TradeLevels = {
  support?: (number | string)[];
  resistance?: (number | string)[];
};

type TradeSetup = {
  entry?: number | string;
  stop_loss?: number | string;
  targets?: TargetLevel[];
};

type TradeRisk = {
  invalidation?: string;
  warnings?: string[];
};

type ParsedTrade = {
  signal: TradeSignal;
  market: TradeMarket;
  analysis: TradeAnalysis;
  levels: TradeLevels;
  trade_setup: TradeSetup;
  risk: TradeRisk;
};

/* ═══════════════════════════════════════════════════════════════
   Decision config
   ═══════════════════════════════════════════════════════════════ */

type DecisionConfig = {
  label: string;
  labelFull: string;
  color: string;
  hex: string;
  bgGlow: string;
  borderColor: string;
  gradientFrom: string;
  Icon: typeof ArrowUpRight;
};

const DECISION_CONFIG: Record<TradeDecision, DecisionConfig> = {
  compra: {
    label: "COMPRA",
    labelFull: "Sinal de Compra",
    color: "text-profit",
    hex: "#22C55E",
    bgGlow: "shadow-[0_0_60px_rgba(34,197,94,0.08)]",
    borderColor: "border-profit/20",
    gradientFrom: "from-profit/10",
    Icon: ArrowUpRight,
  },
  venda: {
    label: "VENDA",
    labelFull: "Sinal de Venda",
    color: "text-loss",
    hex: "#EF4444",
    bgGlow: "shadow-[0_0_60px_rgba(239,68,68,0.08)]",
    borderColor: "border-loss/20",
    gradientFrom: "from-loss/10",
    Icon: ArrowDownRight,
  },
  neutro: {
    label: "NEUTRO",
    labelFull: "Sinal Neutro",
    color: "text-caution",
    hex: "#F59E0B",
    bgGlow: "shadow-[0_0_60px_rgba(245,158,11,0.08)]",
    borderColor: "border-caution/20",
    gradientFrom: "from-caution/10",
    Icon: MinusCircle,
  },
  ficar_de_fora: {
    label: "FICAR DE FORA",
    labelFull: "Ficar de Fora",
    color: "text-muted-foreground",
    hex: "#9CA3AF",
    bgGlow: "shadow-[0_0_60px_rgba(156,163,175,0.05)]",
    borderColor: "border-muted-foreground/20",
    gradientFrom: "from-muted/10",
    Icon: MinusCircle,
  },
};

/* ═══════════════════════════════════════════════════════════════
   Helpers
   ═══════════════════════════════════════════════════════════════ */

function normalizeDecision(raw: string): TradeDecision {
  const lower = raw.toLowerCase().trim();
  if (lower === "compra" || lower === "buy") return "compra";
  if (lower === "venda" || lower === "sell") return "venda";
  if (lower === "ficar_de_fora" || lower === "ficar de fora") return "ficar_de_fora";
  return "neutro";
}

function parseTrade(raw: Record<string, unknown>): ParsedTrade {
  if (raw.signal && typeof raw.signal === "object") {
    const sig = raw.signal as Record<string, unknown>;
    const mkt = (raw.market ?? {}) as Record<string, unknown>;
    const ana = (raw.analysis ?? {}) as Record<string, unknown>;
    const lvl = (raw.levels ?? {}) as Record<string, unknown>;
    const setup = (raw.trade_setup ?? {}) as Record<string, unknown>;
    const rsk = (raw.risk ?? {}) as Record<string, unknown>;

    return {
      signal: {
        decision: normalizeDecision(String(sig.decision ?? "neutro")),
        confidence: typeof sig.confidence === "number" ? sig.confidence : 0,
        technical_score: typeof sig.technical_score === "number" ? sig.technical_score : undefined,
        confluence: typeof sig.confluence === "string" ? sig.confluence : undefined,
      },
      market: {
        symbol: typeof mkt.symbol === "string" ? mkt.symbol : undefined,
        timeframe: typeof mkt.timeframe === "string" ? mkt.timeframe : undefined,
        trend: typeof mkt.trend === "string" ? mkt.trend : undefined,
      },
      analysis: {
        patterns: Array.isArray(ana.patterns) ? (ana.patterns as string[]) : undefined,
        context: typeof ana.context === "string" ? ana.context : undefined,
        main_reason: typeof ana.main_reason === "string" ? ana.main_reason : undefined,
      },
      levels: {
        support: Array.isArray(lvl.support) ? (lvl.support as (number | string)[]) : undefined,
        resistance: Array.isArray(lvl.resistance) ? (lvl.resistance as (number | string)[]) : undefined,
      },
      trade_setup: {
        entry: typeof setup.entry === "number" || typeof setup.entry === "string" ? setup.entry : undefined,
        stop_loss: typeof setup.stop_loss === "number" || typeof setup.stop_loss === "string" ? setup.stop_loss : undefined,
        targets: Array.isArray(setup.targets) ? (setup.targets as TargetLevel[]) : undefined,
      },
      risk: {
        invalidation: typeof rsk.invalidation === "string" ? rsk.invalidation : undefined,
        warnings: Array.isArray(rsk.warnings) ? (rsk.warnings as string[]) : undefined,
      },
    };
  }

  // Legacy flat contract
  return {
    signal: {
      decision: normalizeDecision(String(raw.decision ?? "neutro")),
      confidence: typeof raw.probability === "number" ? raw.probability : 0,
    },
    market: {
      symbol: typeof raw.symbol === "string" ? raw.symbol : undefined,
    },
    analysis: {
      patterns: Array.isArray(raw.identified_patterns)
        ? (raw.identified_patterns as string[])
        : undefined,
      main_reason: typeof raw.thesis === "string" ? raw.thesis : undefined,
    },
    levels: {},
    trade_setup: {},
    risk: {},
  };
}

function fmtPrice(v: number | string): string {
  if (typeof v === "string") {
    const num = parseFloat(v);
    if (isNaN(num)) return v;
    if (v.includes(".") && v.split(".")[1].length === 3) return v.replace(".", ",");
    return num.toLocaleString("pt-BR", { minimumFractionDigits: 3, maximumFractionDigits: 4 });
  }
  return v.toLocaleString("pt-BR", { minimumFractionDigits: 3, maximumFractionDigits: 4 });
}

/* ═══════════════════════════════════════════════════════════════
   Sub-components
   ═══════════════════════════════════════════════════════════════ */

/** Animated confidence / probability bar */
function GradientBar({
  value,
  hex,
  height = "h-1.5",
  showLabel = false,
}: {
  value: number;
  hex: string;
  height?: string;
  showLabel?: boolean;
}) {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div className="flex items-center gap-2.5">
      <div className={cn("flex-1 rounded-full bg-white/[0.04]", height)}>
        <div
          className={cn("rounded-full transition-all duration-700 ease-out", height)}
          style={{
            width: `${clamped}%`,
            background: `linear-gradient(90deg, ${hex}40, ${hex})`,
          }}
        />
      </div>
      {showLabel && (
        <span className="font-mono text-caption font-semibold" style={{ color: hex }}>
          {clamped}%
        </span>
      )}
    </div>
  );
}

/** Price cell in the setup grid */
function PriceCell({
  label,
  value,
  colorClass = "text-foreground",
  labelColor = "text-muted-foreground/60",
}: {
  label: string;
  value: number | string;
  colorClass?: string;
  labelColor?: string;
}) {
  return (
    <div className="rounded-lg border border-border/40 bg-white/[0.02] px-3 py-2 text-center">
      <p className={cn("text-[10px] font-medium uppercase tracking-wider", labelColor)}>{label}</p>
      <p className={cn("font-mono text-data font-semibold", colorClass)}>{fmtPrice(value)}</p>
    </div>
  );
}

/** Stat box (confluence, trend, technical) */
function StatBox({
  icon: IconComponent,
  label,
  value,
  valueColor,
}: {
  icon: typeof Zap;
  label: string;
  value: string;
  valueColor?: string;
}) {
  return (
    <div className="flex-1 rounded-lg border border-border/30 bg-white/[0.02] px-3 py-2.5 text-center">
      <div className="flex items-center justify-center gap-1.5 text-muted-foreground/50">
        <IconComponent className="size-3" />
        <span className="text-[10px] font-medium uppercase tracking-wider">{label}</span>
      </div>
      <p className={cn("mt-0.5 text-data font-bold uppercase", valueColor ?? "text-foreground")}>{value}</p>
    </div>
  );
}

/** Target row with probability bar and risk:reward */
function TargetRow({ target, hex }: { target: TargetLevel; hex: string }) {
  return (
    <div className="group/target flex items-center gap-3 rounded-lg border border-border/20 bg-white/[0.015] px-3 py-2.5 transition-colors hover:bg-white/[0.03]">
      <span
        className="flex size-7 shrink-0 items-center justify-center rounded-md text-[10px] font-bold"
        style={{ background: `${hex}15`, color: hex, border: `1px solid ${hex}30` }}
      >
        {target.label}
      </span>
      <span className="font-mono text-data font-semibold text-foreground">{fmtPrice(target.price)}</span>
      <div className="flex flex-1 items-center gap-2">
        <div className="h-1 flex-1 rounded-full bg-white/[0.04]">
          <div
            className="h-full rounded-full transition-all duration-500"
            style={{
              width: `${target.probability}%`,
              background: `linear-gradient(90deg, ${hex}60, ${hex})`,
            }}
          />
        </div>
        <span className="font-mono text-caption font-bold" style={{ color: hex }}>
          {target.probability}%
        </span>
      </div>
      <span className="font-mono text-[11px] text-muted-foreground/40">{target.risk_reward}</span>
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════════
   Compact Card (inline, clickable)
   ═══════════════════════════════════════════════════════════════ */

function CompactCard({
  trade,
  config,
  imageUrl,
  onClick,
}: {
  trade: ParsedTrade;
  config: DecisionConfig;
  imageUrl?: string | null;
  onClick: () => void;
}) {
  const { Icon } = config;
  const hasSetup = trade.trade_setup.entry != null;

  return (
    <button
      type="button"
      className={cn(
        "group relative w-full cursor-pointer overflow-hidden rounded-xl border text-left transition-all duration-300",
        "hover:ring-1 hover:ring-white/10",
        config.borderColor,
        config.bgGlow,
        "bg-gradient-to-br from-card/80 via-card/60 to-background",
      )}
      onClick={onClick}
    >
      {/* Top accent line */}
      <div className="absolute inset-x-0 top-0 h-px" style={{ background: `linear-gradient(90deg, transparent, ${config.hex}60, transparent)` }} />

      <div className={imageUrl ? "flex flex-col gap-3 p-3 sm:flex-row" : "p-3"}>
        {imageUrl && (
          <img
            src={imageUrl}
            alt="Grafico analisado"
            className="h-40 w-full shrink-0 rounded-lg border border-border/30 object-cover sm:size-24 sm:h-24 sm:w-24"
          />
        )}

        <div className="min-w-0 flex-1">
          {/* Signal header */}
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <div
                className="flex size-8 items-center justify-center rounded-lg"
                style={{ background: `${config.hex}15`, border: `1px solid ${config.hex}25` }}
              >
                <Icon className="size-4" style={{ color: config.hex }} />
              </div>
              <div>
                <p className="text-[9px] font-semibold uppercase tracking-[0.15em] text-muted-foreground/40">
                  Sinal Identificado
                </p>
                <p className={cn("text-data font-bold tracking-wide", config.color)}>
                  {config.label}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              {trade.market.symbol && (
                <span className="font-mono text-data font-bold text-foreground">
                  {trade.market.symbol}
                </span>
              )}
              {trade.market.timeframe && (
                <Badge variant="outline" className="border-border/30 bg-white/[0.03] font-mono text-[10px] text-muted-foreground/60">
                  {trade.market.timeframe}
                </Badge>
              )}
            </div>
          </div>

          {/* Price mini-grid */}
          {hasSetup && (
            <div className="mt-3 grid grid-cols-2 gap-1.5 sm:grid-cols-4">
              {trade.trade_setup.entry != null && (
                <div className="rounded-md border border-border/30 bg-white/[0.02] px-2 py-1.5">
                  <p className="text-[8px] font-medium uppercase tracking-wider text-muted-foreground/40">Entrada</p>
                  <p className="font-mono text-caption font-bold text-foreground">{fmtPrice(trade.trade_setup.entry)}</p>
                </div>
              )}
              {trade.trade_setup.stop_loss != null && (
                <div className="rounded-md border border-loss/15 bg-loss/[0.03] px-2 py-1.5">
                  <p className="text-[8px] font-medium uppercase tracking-wider text-loss/50">Stop Loss</p>
                  <p className="font-mono text-caption font-bold text-loss">{fmtPrice(trade.trade_setup.stop_loss)}</p>
                </div>
              )}
              {trade.trade_setup.targets?.[0] && (
                <div className="rounded-md border border-profit/15 bg-profit/[0.03] px-2 py-1.5">
                  <p className="text-[8px] font-medium uppercase tracking-wider text-profit/50">
                    {trade.trade_setup.targets[0].label}
                  </p>
                  <p className="font-mono text-caption font-bold text-profit">
                    {fmtPrice(trade.trade_setup.targets[0].price)}
                  </p>
                </div>
              )}
              {trade.trade_setup.targets?.[0]?.risk_reward && (
                <div className="rounded-md border border-border/30 bg-white/[0.02] px-2 py-1.5">
                  <p className="text-[8px] font-medium uppercase tracking-wider text-muted-foreground/40">Risco/Retorno</p>
                  <p className="font-mono text-caption font-bold text-info">{trade.trade_setup.targets[0].risk_reward}</p>
                </div>
              )}
            </div>
          )}

          {/* Confidence bar */}
          <div className="mt-3">
            <GradientBar value={trade.signal.confidence} hex={config.hex} showLabel />
          </div>

          {/* Stats row */}
          {(trade.signal.confluence || trade.market.trend || trade.signal.technical_score != null) && (
            <div className="mt-2.5 flex gap-1.5">
              {trade.signal.confluence && (
                <Badge variant="outline" className="border-border/20 bg-white/[0.02] font-mono text-[10px] text-muted-foreground/70">
                  <Zap className="mr-1 size-2.5" />
                  {trade.signal.confluence}
                </Badge>
              )}
              {trade.market.trend && (
                <Badge variant="outline" className={cn(
                  "border-border/20 bg-white/[0.02] text-[10px]",
                  trade.market.trend.toLowerCase().includes("alta") ? "text-profit/70" :
                  trade.market.trend.toLowerCase().includes("baixa") ? "text-loss/70" : "text-muted-foreground/70",
                )}>
                  {trade.market.trend.toLowerCase().includes("alta") ? <TrendingUp className="mr-1 size-2.5" /> :
                   trade.market.trend.toLowerCase().includes("baixa") ? <TrendingDown className="mr-1 size-2.5" /> : null}
                  {trade.market.trend}
                </Badge>
              )}
              {trade.signal.technical_score != null && (
                <Badge variant="outline" className="border-border/20 bg-white/[0.02] font-mono text-[10px] text-muted-foreground/70">
                  <BarChart3 className="mr-1 size-2.5" />
                  {trade.signal.technical_score}
                </Badge>
              )}
            </div>
          )}

          {/* Patterns chips */}
          {trade.analysis.patterns && trade.analysis.patterns.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1">
              {trade.analysis.patterns.slice(0, 3).map((p) => (
                <span
                  key={p}
                  className="rounded-md border border-border/20 bg-white/[0.02] px-1.5 py-0.5 text-[10px] text-muted-foreground/50"
                >
                  {p}
                </span>
              ))}
              {trade.analysis.patterns.length > 3 && (
                <span className="rounded-md px-1.5 py-0.5 text-[10px] text-muted-foreground/30">
                  +{trade.analysis.patterns.length - 3}
                </span>
              )}
            </div>
          )}

          {/* CTA */}
          <p className="mt-2.5 flex items-center gap-1 text-[10px] font-medium text-muted-foreground/30 transition-all group-hover:text-muted-foreground/60">
            Ver analise completa <ChevronRight className="size-3 transition-transform group-hover:translate-x-0.5" />
          </p>
        </div>
      </div>
    </button>
  );
}

/* ═══════════════════════════════════════════════════════════════
   Expanded Terminal View (Dialog)
   ═══════════════════════════════════════════════════════════════ */

function ExpandedView({
  trade,
  config,
  imageUrl,
  resultId,
  slug,
  existingFeedback,
  onFeedbackSubmit,
}: {
  trade: ParsedTrade;
  config: DecisionConfig;
  imageUrl?: string | null;
  resultId?: string | null;
  slug?: string | null;
  existingFeedback?: FlowFeedback | null;
  onFeedbackSubmit?: (resultId: string, feedback: FlowFeedback) => void;
}) {
  const { Icon } = config;
  const [copied, setCopied] = useState(false);
  const hasSetup = trade.trade_setup.entry != null || trade.trade_setup.stop_loss != null;
  const hasTargets = trade.trade_setup.targets && trade.trade_setup.targets.length > 0;
  const hasLevels = (trade.levels.support?.length ?? 0) > 0 || (trade.levels.resistance?.length ?? 0) > 0;

  function handleCopy() {
    const lines: string[] = [];
    lines.push(`${config.label} ${trade.market.symbol ?? ""} ${trade.market.timeframe ?? ""}`);
    if (trade.trade_setup.entry != null) lines.push(`Entrada: ${fmtPrice(trade.trade_setup.entry)}`);
    if (trade.trade_setup.stop_loss != null) lines.push(`Stop: ${fmtPrice(trade.trade_setup.stop_loss)}`);
    trade.trade_setup.targets?.forEach((t) => {
      lines.push(`${t.label}: ${fmtPrice(t.price)} (${t.probability}%, ${t.risk_reward})`);
    });
    navigator.clipboard.writeText(lines.join("\n"));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  const hasAnalysis = !!(trade.analysis.patterns?.length || trade.analysis.main_reason || trade.analysis.context);
  const hasRisk = !!(trade.risk.invalidation || trade.risk.warnings?.length);
  const riskItems: string[] = [];
  if (trade.risk.invalidation) riskItems.push(trade.risk.invalidation);
  if (trade.risk.warnings?.length) riskItems.push(...trade.risk.warnings);

  return (
    <div className="stagger-children space-y-3">
      {/* ─── Signal Header Bar ─── */}
      <div
        className="relative overflow-hidden rounded-xl border px-4 py-3"
        style={{
          borderColor: `${config.hex}25`,
          background: `linear-gradient(135deg, ${config.hex}08, transparent 60%)`,
        }}
      >
        <div
          className="pointer-events-none absolute -right-16 -top-16 size-32 rounded-full blur-[60px]"
          style={{ background: `${config.hex}10` }}
        />
        <div className="relative flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div
              className="flex size-10 shrink-0 items-center justify-center rounded-lg"
              style={{ background: `${config.hex}15`, border: `1px solid ${config.hex}30` }}
            >
              <Icon className="size-5" style={{ color: config.hex }} />
            </div>
            <div>
              <p className="text-[9px] font-semibold uppercase tracking-[0.2em] text-muted-foreground/40">Sinal Identificado</p>
              <p className={cn("text-data font-bold tracking-wide", config.color)}>{config.label}</p>
            </div>
          </div>
          <div className="flex min-w-0 flex-1 items-center gap-3">
            <div className="flex-1">
              <GradientBar value={trade.signal.confidence} hex={config.hex} height="h-1.5" />
            </div>
            <span className={cn("font-mono text-data font-bold", config.color)}>{trade.signal.confidence}%</span>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {trade.market.symbol && (
              <span className="font-mono text-data font-bold text-foreground">{trade.market.symbol}</span>
            )}
            {trade.market.timeframe && (
              <Badge variant="outline" className="border-border/30 bg-white/[0.03] font-mono text-[10px] text-muted-foreground/60">
                {trade.market.timeframe}
              </Badge>
            )}
            <button
              type="button"
              onClick={handleCopy}
              className="rounded-md border border-border/20 bg-white/[0.02] p-1.5 text-muted-foreground/30 transition-colors hover:text-muted-foreground/60"
              title="Copiar setup"
            >
              {copied ? <Check className="size-3" /> : <Copy className="size-3" />}
            </button>
          </div>
        </div>
      </div>

      {/* ─── Main content: Image left + Data right ─── */}
      <div className={cn("grid gap-3", imageUrl ? "sm:grid-cols-[280px_1fr]" : "")}>

        {/* LEFT: Chart image */}
        {imageUrl && (
          <img
            src={imageUrl}
            alt="Grafico analisado"
            className="h-full max-h-72 w-full rounded-lg border border-border/30 object-cover sm:max-h-none"
          />
        )}

        {/* RIGHT: Prices, stats, targets */}
        <div className="space-y-2.5">

          {/* Price grid: Entry / Stop / TP1 / R:R */}
          {hasSetup && (
            <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
              {trade.trade_setup.entry != null && (
                <PriceCell label="Entrada" value={trade.trade_setup.entry} />
              )}
              {trade.trade_setup.stop_loss != null && (
                <PriceCell label="Stop Loss" value={trade.trade_setup.stop_loss} colorClass="text-loss" labelColor="text-loss/50" />
              )}
              {trade.trade_setup.targets?.[0] && (
                <PriceCell label={trade.trade_setup.targets[0].label} value={trade.trade_setup.targets[0].price} colorClass="text-profit" labelColor="text-profit/50" />
              )}
              {trade.trade_setup.targets?.[0]?.risk_reward && (
                <div className="rounded-lg border border-border/40 bg-white/[0.02] px-3 py-2 text-center">
                  <p className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground/60">R/R</p>
                  <p className="font-mono text-data font-semibold text-info">{trade.trade_setup.targets[0].risk_reward}</p>
                </div>
              )}
            </div>
          )}

          {/* Stats row: Confluence / Trend / Technical */}
          {(trade.signal.confluence || trade.market.trend || trade.signal.technical_score != null) && (
            <div className="grid grid-cols-3 gap-1.5">
              {trade.signal.confluence && (
                <StatBox icon={Zap} label="Confluencia" value={trade.signal.confluence} />
              )}
              {trade.market.trend && (
                <StatBox
                  icon={trade.market.trend.toLowerCase().includes("baixa") ? TrendingDown : TrendingUp}
                  label="Tendencia"
                  value={trade.market.trend}
                  valueColor={
                    trade.market.trend.toLowerCase().includes("alta") ? "text-profit" :
                    trade.market.trend.toLowerCase().includes("baixa") ? "text-loss" : undefined
                  }
                />
              )}
              {trade.signal.technical_score != null && (
                <StatBox
                  icon={BarChart3}
                  label="Tecnico"
                  value={`${config.label} ${trade.signal.technical_score >= 80 ? "+" : ""}`}
                  valueColor={config.color}
                />
              )}
            </div>
          )}

          {/* Targets with probability bars */}
          {hasTargets && (trade.trade_setup.targets?.length ?? 0) > 1 && (
            <div>
              <div className="mb-1.5 flex items-center gap-1.5">
                <Crosshair className="size-3 text-muted-foreground/40" />
                <p className="text-[9px] font-semibold uppercase tracking-wider text-muted-foreground/50">
                  Alvos &amp; Probabilidade
                </p>
              </div>
              <div className="space-y-1">
                {trade.trade_setup.targets!.map((t) => (
                  <TargetRow key={t.label} target={t} hex={config.hex} />
                ))}
              </div>
            </div>
          )}

          {/* Support / Resistance inline */}
          {hasLevels && (
            <div className="grid grid-cols-2 gap-1.5">
              {(trade.levels.support?.length ?? 0) > 0 && (
                <div className="rounded-lg border border-profit/10 bg-profit/[0.03] px-2.5 py-2">
                  <p className="mb-0.5 text-[8px] font-bold uppercase tracking-[0.15em] text-profit/50">Suporte</p>
                  <div className="flex gap-3">
                    {trade.levels.support!.map((s) => (
                      <span key={s} className="font-mono text-caption font-semibold text-profit">{fmtPrice(s)}</span>
                    ))}
                  </div>
                </div>
              )}
              {(trade.levels.resistance?.length ?? 0) > 0 && (
                <div className="rounded-lg border border-loss/10 bg-loss/[0.03] px-2.5 py-2">
                  <p className="mb-0.5 text-[8px] font-bold uppercase tracking-[0.15em] text-loss/50">Resistencia</p>
                  <div className="flex gap-3">
                    {trade.levels.resistance!.map((r) => (
                      <span key={r} className="font-mono text-caption font-semibold text-loss">{fmtPrice(r)}</span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* ─── Analysis ─── */}
      {hasAnalysis && (
        <div className="space-y-1 px-1">
          {trade.analysis.patterns && trade.analysis.patterns.length > 0 && (
            <div className="flex items-center gap-1.5">
              <span className="text-[8px] font-bold uppercase tracking-[0.15em] text-muted-foreground/40">Padroes</span>
              {trade.analysis.patterns.map((p) => (
                <span key={p} className="rounded-md border border-primary/15 bg-primary/[0.06] px-1.5 py-0.5 text-[10px] font-medium text-primary/80">{p}</span>
              ))}
            </div>
          )}
          {trade.analysis.main_reason && (
            <p className="text-caption leading-relaxed text-foreground/70">{trade.analysis.main_reason}</p>
          )}
          {trade.analysis.context && (
            <p className="text-caption leading-relaxed text-muted-foreground/50">{trade.analysis.context}</p>
          )}
        </div>
      )}

      {/* ─── Risk: subtle inline, yellow text ─── */}
      {hasRisk && (
        <div className="flex items-start gap-1.5 px-1">
          <AlertTriangle className="mt-0.5 size-3 shrink-0 text-caution/50" />
          <p className="text-[11px] leading-relaxed text-caution/60">
            {riskItems.join(" \u00B7 ")}
          </p>
        </div>
      )}

      {/* ─── Feedback ─── */}
      {resultId && slug && (
        <FlowFeedbackForm
          slug={slug}
          resultId={resultId}
          existingFeedback={existingFeedback}
          onFeedbackSubmit={onFeedbackSubmit}
        />
      )}
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════════
   Main Export
   ═══════════════════════════════════════════════════════════════ */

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
  const trade = parseTrade(raw);
  const config = DECISION_CONFIG[trade.signal.decision] ?? DECISION_CONFIG.neutro;

  function handleOpenChange(value: boolean) {
    setOpen(value);
    if (!value && onClose) onClose();
  }

  return (
    <>
      <CompactCard
        trade={trade}
        config={config}
        imageUrl={imageUrl}
        onClick={() => setOpen(true)}
      />

      <Dialog open={open} onOpenChange={handleOpenChange}>
        <DialogContent className="max-h-[85vh] gap-0 overflow-y-auto border-border/20 bg-background p-4 sm:max-w-4xl sm:p-5">
          <DialogHeader className="mb-5">
            <DialogTitle className="text-data font-semibold text-foreground/80">
              Analise de Trade
            </DialogTitle>
          </DialogHeader>
          <ExpandedView
            trade={trade}
            config={config}
            imageUrl={imageUrl}
            resultId={resultId}
            slug={slug}
            existingFeedback={existingFeedback}
            onFeedbackSubmit={onFeedbackSubmit}
          />
        </DialogContent>
      </Dialog>
    </>
  );
}
