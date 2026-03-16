import { Briefcase } from "lucide-react";

import { Skeleton } from "../ui/skeleton";
import type { InvestmentData } from "../../lib/investments";
import {
  formatCurrency,
  INVESTMENT_TYPE_LABELS,
} from "../../lib/investments";

type InvestmentsListProps = {
  investments: InvestmentData[];
  isLoading: boolean;
  error: string | null;
};

function ListSkeleton() {
  return (
    <div className="space-y-3">
      {[1, 2, 3].map((i) => (
        <div key={i} className="rounded-xl border border-border/40 bg-card p-4">
          <Skeleton className="h-4 w-32" />
          <div className="mt-3 space-y-2">
            <Skeleton className="h-8 w-full" />
            <Skeleton className="h-8 w-full" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function InvestmentsList({ investments, isLoading, error }: InvestmentsListProps) {
  if (isLoading) return <ListSkeleton />;

  if (error) {
    return (
      <div className="rounded-lg border border-destructive/30 bg-destructive/5 px-4 py-3 text-sm text-destructive">
        {error}
      </div>
    );
  }

  if (investments.length === 0) return null;

  // Group by institution
  const grouped: Record<string, InvestmentData[]> = {};
  for (const inv of investments) {
    const key = inv.institutionName ?? "Outros";
    if (!grouped[key]) grouped[key] = [];
    grouped[key].push(inv);
  }

  return (
    <section className="space-y-4">
      <div className="flex items-center gap-3">
        <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
          <Briefcase className="size-3.5 text-primary" />
        </div>
        <h2 className="text-[15px] tracking-tight text-foreground/80">
          Investimentos por Instituicao
        </h2>
        <div className="h-px flex-1 bg-gradient-to-r from-border/15 to-transparent" />
      </div>

      {Object.entries(grouped).map(([institution, items]) => {
        const instTotal = items.reduce((sum, i) => sum + i.balance, 0);
        return (
          <div
            key={institution}
            className="rounded-xl border border-border/40 bg-card"
          >
            {/* Institution header */}
            <div className="flex items-center justify-between border-b border-border/20 px-4 py-3">
              <p className="text-sm font-medium">{institution}</p>
              <p className="font-mono text-sm font-semibold">
                {formatCurrency(instTotal)}
              </p>
            </div>

            {/* Investment rows */}
            <div className="divide-y divide-border/10">
              {items.map((inv) => (
                <div
                  key={inv.investmentId}
                  className="flex items-center gap-3 px-4 py-2.5"
                >
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm">{inv.name}</p>
                    <p className="text-[11px] text-muted-foreground">
                      {INVESTMENT_TYPE_LABELS[inv.type] ?? inv.type}
                      {inv.subtype && ` · ${inv.subtype}`}
                      {inv.rateType && ` · ${inv.rateType}`}
                      {inv.rate != null && ` ${inv.rate}%`}
                    </p>
                  </div>

                  {inv.quantity != null && (
                    <div className="text-right">
                      <p className="font-mono text-xs text-muted-foreground">
                        {inv.quantity.toLocaleString("pt-BR")} cotas
                      </p>
                    </div>
                  )}

                  <div className="w-28 text-right">
                    <p className="font-mono text-sm">
                      {formatCurrency(inv.balance)}
                    </p>
                    {inv.amountProfit != null && (
                      <p
                        className={`font-mono text-[11px] ${
                          inv.amountProfit >= 0
                            ? "text-emerald-500"
                            : "text-red-500"
                        }`}
                      >
                        {inv.amountProfit >= 0 ? "+" : ""}
                        {formatCurrency(inv.amountProfit)}
                      </p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        );
      })}
    </section>
  );
}
