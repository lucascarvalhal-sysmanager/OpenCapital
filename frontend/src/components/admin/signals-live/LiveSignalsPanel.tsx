"use client";

import { useState } from "react";
import {
  ArrowDown,
  ArrowUp,
  Activity,
  Filter,
  TrendingUp,
  TrendingDown,
  Minus,
  Target,
  ShieldAlert,
  Clock,
} from "lucide-react";
import type { FuturesSignal, LiveSignalsResponse } from "./types";

function DecisionBadge({ decision }: { decision: string }) {
  const isCompra = decision === "compra";
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
        isCompra
          ? "bg-profit/10 text-profit border border-profit/20"
          : "bg-loss/10 text-loss border border-loss/20"
      }`}
    >
      {isCompra ? <ArrowUp className="size-3" /> : <ArrowDown className="size-3" />}
      {decision.toUpperCase()}
    </span>
  );
}

function CenarioBadge({ cenario }: { cenario: string }) {
  const colors: Record<string, string> = {
    forte: "bg-profit/10 text-profit border-profit/20",
    medio: "bg-warning/10 text-warning border-warning/20",
    fraco: "bg-muted/30 text-muted-foreground border-border/40",
  };
  return (
    <span className={`inline-flex rounded-full border px-2 py-0.5 text-xs ${colors[cenario] ?? colors.fraco}`}>
      {cenario}
    </span>
  );
}

function TrendIcon({ trend }: { trend: string }) {
  if (trend === "alta") return <TrendingUp className="size-3.5 text-profit" />;
  if (trend === "baixa") return <TrendingDown className="size-3.5 text-loss" />;
  return <Minus className="size-3.5 text-muted-foreground" />;
}

function ConfidenceBar({ value }: { value: number }) {
  const color = value >= 60 ? "bg-profit" : value >= 40 ? "bg-warning" : "bg-muted-foreground";
  return (
    <div className="flex items-center gap-2">
      <div className="flex h-1.5 w-16 overflow-hidden rounded-full bg-muted/30">
        <div className={`${color} rounded-full transition-all`} style={{ width: `${value}%` }} />
      </div>
      <span className="text-mono-sm">{value}</span>
    </div>
  );
}

function fmtPrice(v: number): string {
  return v.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function SignalRow({ symbol, signal }: { symbol: string; signal: FuturesSignal }) {
  const s = signal.signal;
  const m = signal.market;
  const meta = signal.metadata;
  const setup = signal.trade_setup;

  return (
    <tr className="border-b border-border/20 transition-colors hover:bg-muted/20">
      <td className="px-4 py-3 font-semibold">{symbol}</td>
      <td className="px-4 py-3"><DecisionBadge decision={s.decision} /></td>
      <td className="px-4 py-3"><CenarioBadge cenario={signal.analysis.cenario} /></td>
      <td className="px-4 py-3"><ConfidenceBar value={s.confidence} /></td>
      <td className="px-4 py-3">
        <div className="flex items-center gap-1">
          <TrendIcon trend={m.trend} />
          <span className="text-mono-sm">{m.trend}</span>
        </div>
      </td>
      <td className="px-4 py-3 text-mono-sm">{fmtPrice(setup.entry)}</td>
      <td className="px-4 py-3 text-mono-sm text-profit">{fmtPrice(setup.targets[0]?.price ?? 0)}</td>
      <td className="px-4 py-3 text-mono-sm text-loss">{fmtPrice(setup.stop_loss)}</td>
      <td className="px-4 py-3 text-mono-sm">{meta.rsi_14.toFixed(0)}</td>
      <td className="px-4 py-3 text-mono-sm">{meta.adx.toFixed(0)}</td>
      <td className="px-4 py-3 text-mono-sm">{meta.macd_histogram > 0 ? "+" : ""}{meta.macd_histogram.toFixed(1)}</td>
      <td className="px-4 py-3 text-caption text-muted-foreground">{s.confluence}</td>
    </tr>
  );
}

export function LiveSignalsPanel({ data }: { data: LiveSignalsResponse | null }) {
  const [symbolFilter, setSymbolFilter] = useState<string>("");

  if (!data || data.count === 0) {
    return (
      <div className="rounded-xl border border-border/40 bg-card/60 p-8 text-center backdrop-blur-sm">
        <Activity className="mx-auto mb-3 size-8 text-muted-foreground/40" />
        <p className="text-data text-muted-foreground">Nenhum sinal live disponivel.</p>
        <p className="text-caption text-muted-foreground/60">Aguardando proximo refresh do Cloud Scheduler.</p>
      </div>
    );
  }

  const allEntries = Object.entries(data.signals);
  const symbols = allEntries.map(([s]) => s).sort();
  const entries = symbolFilter
    ? allEntries.filter(([s]) => s === symbolFilter)
    : allEntries;

  return (
    <div className="space-y-4">
      {/* Filter by symbol */}
      <div className="flex items-center gap-2">
        <Filter className="size-3.5 text-muted-foreground" />
        <select
          value={symbolFilter}
          onChange={(e) => setSymbolFilter(e.target.value)}
          className="h-8 rounded-md border border-border/40 bg-card/60 px-2 text-sm text-foreground backdrop-blur-sm"
        >
          <option value="">Todos os ativos</option>
          {symbols.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
        {symbolFilter && (
          <button
            onClick={() => setSymbolFilter("")}
            className="text-xs text-muted-foreground hover:text-foreground"
          >
            Limpar
          </button>
        )}
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-lg border border-border/40 bg-card/60 p-4 backdrop-blur-sm">
          <p className="text-overline text-muted-foreground/60">ATIVOS</p>
          <p className="mt-1 text-price font-bold">{entries.length}</p>
        </div>
        <div className="rounded-lg border border-border/40 bg-card/60 p-4 backdrop-blur-sm">
          <p className="text-overline text-muted-foreground/60">REFRESH</p>
          <p className="mt-1 text-data text-muted-foreground">
            {data.last_refresh ? new Date(data.last_refresh).toLocaleTimeString("pt-BR") : "—"}
          </p>
        </div>
        <div className="rounded-lg border border-border/40 bg-card/60 p-4 backdrop-blur-sm">
          <p className="text-overline text-muted-foreground/60">COMPRAS</p>
          <p className="mt-1 text-price font-bold text-profit">
            {entries.filter(([, s]) => s.signal.decision === "compra").length}
          </p>
        </div>
        <div className="rounded-lg border border-border/40 bg-card/60 p-4 backdrop-blur-sm">
          <p className="text-overline text-muted-foreground/60">VENDAS</p>
          <p className="mt-1 text-price font-bold text-loss">
            {entries.filter(([, s]) => s.signal.decision === "venda").length}
          </p>
        </div>
      </div>

      {/* Signals table */}
      <div className="overflow-x-auto rounded-xl border border-border/40 bg-card/60 backdrop-blur-sm">
        <table className="w-full text-data">
          <thead className="bg-muted/30 text-xs uppercase tracking-wider text-muted-foreground">
            <tr>
              <th className="px-4 py-3 text-left font-medium">Ativo</th>
              <th className="px-4 py-3 text-left font-medium">Decisao</th>
              <th className="px-4 py-3 text-left font-medium">Cenario</th>
              <th className="px-4 py-3 text-left font-medium">Confianca</th>
              <th className="px-4 py-3 text-left font-medium">Trend</th>
              <th className="px-4 py-3 text-left font-medium">Entrada</th>
              <th className="px-4 py-3 text-left font-medium">TP1</th>
              <th className="px-4 py-3 text-left font-medium">Stop</th>
              <th className="px-4 py-3 text-left font-medium">RSI</th>
              <th className="px-4 py-3 text-left font-medium">ADX</th>
              <th className="px-4 py-3 text-left font-medium">MACD</th>
              <th className="px-4 py-3 text-left font-medium">Conflu.</th>
            </tr>
          </thead>
          <tbody>
            {entries.map(([symbol, signal]) => (
              <SignalRow key={symbol} symbol={symbol} signal={signal} />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
