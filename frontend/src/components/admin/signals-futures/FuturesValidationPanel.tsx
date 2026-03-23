"use client";

import { CheckCircle2, XCircle, Clock, Trophy, ShieldAlert, Target } from "lucide-react";
import type { ValidationResponse, ValidationEntry } from "./types";

function OutcomeBadge({ outcome }: { outcome: string }) {
  const config: Record<string, { label: string; cls: string; icon: React.ReactNode }> = {
    target_1: { label: "TP1", cls: "bg-profit/10 text-profit border-profit/20", icon: <Target className="size-3" /> },
    target_2: { label: "TP2", cls: "bg-profit/10 text-profit border-profit/20", icon: <Trophy className="size-3" /> },
    stop_loss: { label: "STOP", cls: "bg-loss/10 text-loss border-loss/20", icon: <XCircle className="size-3" /> },
    expirado: { label: "EXP", cls: "bg-muted/30 text-muted-foreground border-border/40", icon: <Clock className="size-3" /> },
  };
  const c = config[outcome] ?? config.expirado;
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium ${c.cls}`}>
      {c.icon} {c.label}
    </span>
  );
}

function fmtPrice(v: number): string {
  return v.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function WinRateRing({ rate }: { rate: number }) {
  const r = 36;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - rate / 100);
  const color = rate >= 90 ? "text-profit" : rate >= 80 ? "text-warning" : "text-loss";

  return (
    <div className="relative flex size-28 items-center justify-center">
      <svg className="absolute -rotate-90" width="112" height="112" viewBox="0 0 80 80">
        <circle cx="40" cy="40" r={r} fill="none" strokeWidth="6" className="stroke-muted/20" />
        <circle
          cx="40" cy="40" r={r} fill="none" strokeWidth="6"
          strokeDasharray={circ} strokeDashoffset={offset}
          strokeLinecap="round"
          className={`${color} stroke-current transition-all duration-1000`}
        />
      </svg>
      <div className="text-center">
        <p className="text-2xl font-bold">{rate.toFixed(1)}%</p>
        <p className="text-[10px] uppercase tracking-wider text-muted-foreground">win rate</p>
      </div>
    </div>
  );
}

export function FuturesValidationPanel({ data }: { data: ValidationResponse | null }) {
  if (!data) {
    return (
      <div className="rounded-xl border border-border/40 bg-card/60 p-8 text-center backdrop-blur-sm">
        <ShieldAlert className="mx-auto mb-3 size-8 text-muted-foreground/40" />
        <p className="text-data text-muted-foreground">Nenhuma validacao disponivel.</p>
      </div>
    );
  }

  const { summary, validations } = data;
  const decided = summary.target_1 + summary.target_2 + summary.stop_loss;

  return (
    <div className="space-y-4">
      {/* KPI cards */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-6">
        <div className="col-span-2 flex items-center justify-center rounded-lg border border-border/40 bg-card/60 p-4 backdrop-blur-sm sm:row-span-2">
          <WinRateRing rate={summary.win_rate} />
        </div>
        <div className="rounded-lg border border-border/40 bg-card/60 p-4 backdrop-blur-sm">
          <p className="text-overline text-muted-foreground/60">TOTAL</p>
          <p className="mt-1 text-price font-bold">{summary.total}</p>
        </div>
        <div className="rounded-lg border border-border/40 bg-card/60 p-4 backdrop-blur-sm">
          <p className="text-overline text-muted-foreground/60">DECIDIDOS</p>
          <p className="mt-1 text-price font-bold">{decided}</p>
        </div>
        <div className="rounded-lg border border-profit/20 bg-profit/5 p-4 backdrop-blur-sm">
          <p className="text-overline text-profit/70">TP1 + TP2</p>
          <p className="mt-1 text-price font-bold text-profit">{summary.target_1 + summary.target_2}</p>
        </div>
        <div className="rounded-lg border border-loss/20 bg-loss/5 p-4 backdrop-blur-sm">
          <p className="text-overline text-loss/70">STOPS</p>
          <p className="mt-1 text-price font-bold text-loss">{summary.stop_loss}</p>
        </div>
        <div className="rounded-lg border border-border/40 bg-card/60 p-4 backdrop-blur-sm">
          <p className="text-overline text-muted-foreground/60">TP1</p>
          <p className="mt-1 text-data font-semibold">{summary.target_1}</p>
        </div>
        <div className="rounded-lg border border-border/40 bg-card/60 p-4 backdrop-blur-sm">
          <p className="text-overline text-muted-foreground/60">TP2</p>
          <p className="mt-1 text-data font-semibold">{summary.target_2}</p>
        </div>
        <div className="rounded-lg border border-border/40 bg-card/60 p-4 backdrop-blur-sm">
          <p className="text-overline text-muted-foreground/60">EXPIRADOS</p>
          <p className="mt-1 text-data font-semibold">{summary.expirado}</p>
        </div>
        <div className="rounded-lg border border-border/40 bg-card/60 p-4 backdrop-blur-sm">
          <p className="text-overline text-muted-foreground/60">DATA</p>
          <p className="mt-1 text-data text-muted-foreground">{data.date}</p>
        </div>
      </div>

      {/* Validations table */}
      {validations.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-border/40 bg-card/60 backdrop-blur-sm">
          <table className="w-full text-data">
            <thead className="bg-muted/30 text-xs uppercase tracking-wider text-muted-foreground">
              <tr>
                <th className="px-4 py-3 text-left font-medium">Hora</th>
                <th className="px-4 py-3 text-left font-medium">Ativo</th>
                <th className="px-4 py-3 text-left font-medium">Decisao</th>
                <th className="px-4 py-3 text-left font-medium">Cenario</th>
                <th className="px-4 py-3 text-left font-medium">Resultado</th>
                <th className="px-4 py-3 text-left font-medium">Entrada</th>
                <th className="px-4 py-3 text-left font-medium">TP1</th>
                <th className="px-4 py-3 text-left font-medium">Stop</th>
                <th className="px-4 py-3 text-left font-medium">Tempo</th>
                <th className="px-4 py-3 text-left font-medium">PnL</th>
              </tr>
            </thead>
            <tbody>
              {validations.slice(0, 50).map((v, i) => (
                <tr key={i} className="border-b border-border/20 transition-colors hover:bg-muted/20">
                  <td className="px-4 py-2 text-mono-sm text-muted-foreground">
                    {v.created_at ? new Date(v.created_at).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" }) : "—"}
                  </td>
                  <td className="px-4 py-2 font-semibold">{v.symbol}</td>
                  <td className="px-4 py-2">
                    <span className={v.decision === "compra" ? "text-profit" : "text-loss"}>
                      {v.decision.toUpperCase()}
                    </span>
                  </td>
                  <td className="px-4 py-2 text-xs text-muted-foreground">{v.cenario}</td>
                  <td className="px-4 py-2"><OutcomeBadge outcome={v.outcome} /></td>
                  <td className="px-4 py-2 text-mono-sm">{fmtPrice(v.entry_price)}</td>
                  <td className="px-4 py-2 text-mono-sm text-profit">{fmtPrice(v.target_1)}</td>
                  <td className="px-4 py-2 text-mono-sm text-loss">{fmtPrice(v.stop_loss)}</td>
                  <td className="px-4 py-2 text-mono-sm text-muted-foreground">
                    {v.tp1_hit_min != null ? `${v.tp1_hit_min}min` : v.stop_hit_min != null ? `${v.stop_hit_min}min` : "—"}
                  </td>
                  <td className={`px-4 py-2 text-mono-sm font-medium ${v.pnl_percent >= 0 ? "text-profit" : "text-loss"}`}>
                    {v.pnl_percent >= 0 ? "+" : ""}{v.pnl_percent.toFixed(2)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {validations.length > 50 && (
            <p className="p-3 text-center text-caption text-muted-foreground">
              Mostrando 50 de {validations.length} validacoes
            </p>
          )}
        </div>
      )}
    </div>
  );
}
