"use client";

import { ArrowDownLeft, ArrowUpRight, Receipt, Repeat2 } from "lucide-react";

import { Skeleton } from "../ui/skeleton";
import type { TransactionData, InvestmentPeriod } from "../../lib/investments";
import {
  formatCurrency,
  formatDate,
  getPeriodLabel,
  TRANSACTION_TYPE_LABELS,
} from "../../lib/investments";
import { cn } from "../../lib/utils";

type PluggyItem = {
  item_id: string;
  institution_name: string;
};

type TransactionHistoryProps = {
  transactions: TransactionData[];
  isLoading: boolean;
  error: string | null;
  period: InvestmentPeriod;
  selectedItemId: string | null;
  items: PluggyItem[];
  onPeriodChange: (period: InvestmentPeriod) => void;
  onItemChange: (itemId: string | null) => void;
};

const PERIODS: InvestmentPeriod[] = ["7d", "30d", "90d", "ytd", "all"];

const TXN_ICON_MAP: Record<string, { Icon: typeof ArrowUpRight; color: string; bg: string }> = {
  BUY: { Icon: ArrowDownLeft, color: "text-profit", bg: "bg-profit/10" },
  SELL: { Icon: ArrowUpRight, color: "text-loss", bg: "bg-loss/10" },
  TAX: { Icon: Receipt, color: "text-caution", bg: "bg-caution/10" },
  TRANSFER: { Icon: Repeat2, color: "text-info", bg: "bg-info/10" },
};

function HistorySkeleton() {
  return (
    <div className="space-y-2">
      {[1, 2, 3, 4, 5].map((i) => (
        <div key={i} className="flex items-center gap-4 rounded-xl px-4 py-3">
          <Skeleton className="size-9 rounded-xl" />
          <div className="flex-1 space-y-1.5">
            <Skeleton className="h-3.5 w-32" />
            <Skeleton className="h-2.5 w-20" />
          </div>
          <Skeleton className="h-4 w-20" />
        </div>
      ))}
    </div>
  );
}

export function TransactionHistory({
  transactions,
  isLoading,
  error,
  period,
  selectedItemId,
  items,
  onPeriodChange,
  onItemChange,
}: TransactionHistoryProps) {
  return (
    <section className="space-y-5">
      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3">
        {/* Period pills */}
        <div className="inline-flex items-center gap-px rounded-xl border border-border/10 bg-card p-1">
          {PERIODS.map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => onPeriodChange(p)}
              className={cn(
                "rounded-lg px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider transition-all duration-200",
                p === period
                  ? "bg-primary/15 text-primary shadow-sm shadow-primary/5"
                  : "text-muted-foreground/30 hover:text-muted-foreground/60",
              )}
            >
              {getPeriodLabel(p)}
            </button>
          ))}
        </div>

        {/* Institution filter */}
        {items.length > 1 && (
          <select
            value={selectedItemId ?? ""}
            onChange={(e) => onItemChange(e.target.value || null)}
            className="h-8 rounded-lg border border-border/10 bg-card px-3 font-mono text-[11px] text-foreground/70 outline-none transition-colors focus:border-primary/30"
          >
            <option value="">Todas instituicoes</option>
            {items.map((item) => (
              <option key={item.item_id} value={item.item_id}>
                {item.institution_name}
              </option>
            ))}
          </select>
        )}

        {/* Count badge */}
        {!isLoading && transactions.length > 0 && (
          <span className="ml-auto font-mono text-[10px] text-muted-foreground/30">
            {transactions.length} transacoes
          </span>
        )}
      </div>

      {/* Content */}
      {isLoading && <HistorySkeleton />}

      {error && (
        <div className="rounded-xl border border-loss/20 bg-loss/5 px-5 py-4 text-sm text-loss/80">
          {error}
        </div>
      )}

      {!isLoading && !error && transactions.length === 0 && (
        <div className="rounded-2xl border border-dashed border-border/10 p-10 text-center">
          <p className="text-[12px] text-muted-foreground/40">
            Nenhuma transacao encontrada no periodo selecionado.
          </p>
        </div>
      )}

      {!isLoading && !error && transactions.length > 0 && (
        <div className="overflow-hidden rounded-2xl border border-border/10 bg-card">
          <div className="divide-y divide-border/6">
            {transactions.map((txn) => {
              const meta = TXN_ICON_MAP[txn.type] ?? TXN_ICON_MAP.TRANSFER;
              const TxnIcon = meta.Icon;
              const isInflow = txn.type === "BUY" || txn.type === "TRANSFER";

              return (
                <div
                  key={txn.transactionId}
                  className="group flex items-center gap-4 px-5 py-3.5 transition-colors hover:bg-muted/5"
                >
                  {/* Icon */}
                  <div
                    className={cn(
                      "flex size-9 shrink-0 items-center justify-center rounded-xl transition-transform group-hover:scale-105",
                      meta.bg,
                    )}
                  >
                    <TxnIcon className={cn("size-4", meta.color)} />
                  </div>

                  {/* Details */}
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-[13px] font-medium text-foreground/80">
                      {txn.description || TRANSACTION_TYPE_LABELS[txn.type] || txn.type}
                    </p>
                    <div className="mt-0.5 flex items-center gap-2">
                      <span className="font-mono text-[10px] text-muted-foreground/35">
                        {formatDate(txn.date)}
                      </span>
                      <span
                        className={cn(
                          "rounded px-1.5 py-[1px] text-[8px] font-bold uppercase tracking-wider",
                          meta.bg, meta.color,
                        )}
                      >
                        {TRANSACTION_TYPE_LABELS[txn.type] ?? txn.type}
                      </span>
                    </div>
                  </div>

                  {/* Quantity */}
                  {txn.quantity != null && txn.quantity > 0 && (
                    <span className="hidden font-mono text-[11px] text-muted-foreground/30 sm:block">
                      {txn.quantity.toLocaleString("pt-BR")} un.
                    </span>
                  )}

                  {/* Amount */}
                  <div className="shrink-0 text-right">
                    <p
                      className={cn(
                        "font-mono text-[13px] font-semibold",
                        isInflow ? "text-foreground/80" : "text-loss/70",
                      )}
                    >
                      {isInflow ? "+" : "-"}{formatCurrency(Math.abs(txn.amount))}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
