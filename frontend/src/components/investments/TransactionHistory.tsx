import { ArrowDownUp } from "lucide-react";

import { Skeleton } from "../ui/skeleton";
import type { TransactionData, InvestmentPeriod } from "../../lib/investments";
import {
  formatCurrency,
  formatDate,
  getPeriodLabel,
  TRANSACTION_TYPE_LABELS,
} from "../../lib/investments";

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

const TXN_TYPE_COLORS: Record<string, string> = {
  BUY: "text-emerald-500",
  SELL: "text-red-500",
  TAX: "text-amber-500",
  TRANSFER: "text-blue-500",
};

function HistorySkeleton() {
  return (
    <div className="space-y-2">
      {[1, 2, 3, 4].map((i) => (
        <Skeleton key={i} className="h-10 w-full" />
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
    <section className="space-y-4">
      <div className="flex items-center gap-3">
        <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
          <ArrowDownUp className="size-3.5 text-primary" />
        </div>
        <h2 className="text-[15px] tracking-tight text-foreground/80">
          Historico de Transacoes
        </h2>
        <div className="h-px flex-1 bg-gradient-to-r from-border/15 to-transparent" />
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-end gap-4">
        <div className="space-y-1.5">
          <label className="text-[9px] font-bold uppercase tracking-wider text-muted-foreground/60">
            Periodo
          </label>
          <select
            value={period}
            onChange={(e) => onPeriodChange(e.target.value as InvestmentPeriod)}
            className="h-9 rounded-lg border border-border/40 bg-card px-3 text-sm"
          >
            {PERIODS.map((p) => (
              <option key={p} value={p}>
                {getPeriodLabel(p)}
              </option>
            ))}
          </select>
        </div>

        {items.length > 1 && (
          <div className="space-y-1.5">
            <label className="text-[9px] font-bold uppercase tracking-wider text-muted-foreground/60">
              Instituicao
            </label>
            <select
              value={selectedItemId ?? ""}
              onChange={(e) => onItemChange(e.target.value || null)}
              className="h-9 rounded-lg border border-border/40 bg-card px-3 text-sm"
            >
              <option value="">Todas</option>
              {items.map((item) => (
                <option key={item.item_id} value={item.item_id}>
                  {item.institution_name}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* Content */}
      {isLoading && <HistorySkeleton />}

      {error && (
        <div className="rounded-lg border border-destructive/30 bg-destructive/5 px-4 py-3 text-sm text-destructive">
          {error}
        </div>
      )}

      {!isLoading && !error && transactions.length === 0 && (
        <div className="rounded-xl border border-dashed border-border/15 p-8 text-center">
          <p className="text-sm text-muted-foreground/60">
            Nenhuma transacao encontrada no periodo selecionado.
          </p>
        </div>
      )}

      {!isLoading && !error && transactions.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-border/40">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border/20 bg-muted/30">
                <th className="px-4 py-2.5 text-left text-[10px] font-bold uppercase tracking-wider text-muted-foreground/60">
                  Data
                </th>
                <th className="px-4 py-2.5 text-left text-[10px] font-bold uppercase tracking-wider text-muted-foreground/60">
                  Tipo
                </th>
                <th className="px-4 py-2.5 text-left text-[10px] font-bold uppercase tracking-wider text-muted-foreground/60">
                  Descricao
                </th>
                <th className="px-4 py-2.5 text-right text-[10px] font-bold uppercase tracking-wider text-muted-foreground/60">
                  Qtd.
                </th>
                <th className="px-4 py-2.5 text-right text-[10px] font-bold uppercase tracking-wider text-muted-foreground/60">
                  Valor
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/10">
              {transactions.map((txn) => (
                <tr key={txn.transactionId} className="hover:bg-muted/10">
                  <td className="whitespace-nowrap px-4 py-2.5 font-mono text-xs">
                    {formatDate(txn.date)}
                  </td>
                  <td className="px-4 py-2.5">
                    <span
                      className={`text-xs font-medium ${
                        TXN_TYPE_COLORS[txn.type] ?? "text-foreground"
                      }`}
                    >
                      {TRANSACTION_TYPE_LABELS[txn.type] ?? txn.type}
                    </span>
                  </td>
                  <td className="max-w-[200px] truncate px-4 py-2.5 text-xs text-muted-foreground">
                    {txn.description ?? "—"}
                  </td>
                  <td className="whitespace-nowrap px-4 py-2.5 text-right font-mono text-xs">
                    {txn.quantity != null
                      ? txn.quantity.toLocaleString("pt-BR")
                      : "—"}
                  </td>
                  <td className="whitespace-nowrap px-4 py-2.5 text-right font-mono text-xs font-medium">
                    {formatCurrency(txn.amount)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
