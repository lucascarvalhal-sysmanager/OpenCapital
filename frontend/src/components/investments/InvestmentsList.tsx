"use client";

import { useState } from "react";
import { Building2, ChevronDown, ChevronRight, TrendingUp, TrendingDown } from "lucide-react";

import { Skeleton } from "../ui/skeleton";
import type { InvestmentData } from "../../lib/investments";
import {
  formatCurrency,
  INVESTMENT_TYPE_LABELS,
} from "../../lib/investments";
import { cn } from "../../lib/utils";

type InvestmentsListProps = {
  investments: InvestmentData[];
  isLoading: boolean;
  error: string | null;
};

const TYPE_DOT_COLORS: Record<string, string> = {
  FIXED_INCOME: "bg-blue-500",
  SECURITY: "bg-indigo-400",
  MUTUAL_FUND: "bg-violet-400",
  EQUITY: "bg-emerald-500",
  ETF: "bg-amber-500",
  COE: "bg-rose-500",
};

function ListSkeleton() {
  return (
    <div className="space-y-4">
      {[1, 2].map((i) => (
        <div key={i} className="rounded-2xl border border-border/10 bg-card">
          <div className="flex items-center gap-3 border-b border-border/8 p-5">
            <Skeleton className="size-10 rounded-xl" />
            <div className="flex-1 space-y-2">
              <Skeleton className="h-4 w-32" />
              <Skeleton className="h-3 w-20" />
            </div>
            <Skeleton className="h-5 w-28" />
          </div>
          <div className="space-y-0 divide-y divide-border/6 px-5">
            {[1, 2, 3].map((j) => (
              <div key={j} className="flex items-center py-3.5">
                <Skeleton className="h-4 w-40 flex-1" />
                <Skeleton className="h-4 w-24" />
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

function InstitutionGroup({
  institution,
  items,
  defaultOpen = true,
}: {
  institution: string;
  items: InvestmentData[];
  defaultOpen?: boolean;
}) {
  const [isOpen, setIsOpen] = useState(defaultOpen);
  const instTotal = items.reduce((sum, i) => sum + i.balance, 0);
  const instProfit = items.reduce((sum, i) => sum + (i.amountProfit ?? 0), 0);

  return (
    <div className="overflow-hidden rounded-2xl border border-border/10 bg-card transition-all hover:border-border/20">
      {/* Institution header */}
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="flex w-full items-center gap-4 p-5 text-left transition-colors hover:bg-card/80"
      >
        <div className="flex size-10 shrink-0 items-center justify-center rounded-xl border border-border/15 bg-gradient-to-br from-muted/50 to-muted/20">
          <Building2 className="size-4.5 text-muted-foreground/60" />
        </div>

        <div className="min-w-0 flex-1">
          <p className="text-[14px] font-semibold tracking-tight text-foreground/85">
            {institution}
          </p>
          <p className="mt-0.5 text-[10px] text-muted-foreground/40">
            {items.length} {items.length === 1 ? "investimento" : "investimentos"}
          </p>
        </div>

        <div className="text-right">
          <p className="font-mono text-[15px] font-bold tracking-tight text-foreground/90">
            {formatCurrency(instTotal)}
          </p>
          {instProfit !== 0 && (
            <div className="mt-0.5 flex items-center justify-end gap-1">
              {instProfit >= 0 ? (
                <TrendingUp className="size-2.5 text-profit/70" />
              ) : (
                <TrendingDown className="size-2.5 text-loss/70" />
              )}
              <span
                className={cn(
                  "font-mono text-[10px] font-semibold",
                  instProfit >= 0 ? "text-profit/70" : "text-loss/70",
                )}
              >
                {instProfit >= 0 ? "+" : ""}{formatCurrency(instProfit)}
              </span>
            </div>
          )}
        </div>

        <div className="shrink-0 pl-1">
          {isOpen ? (
            <ChevronDown className="size-4 text-muted-foreground/30" />
          ) : (
            <ChevronRight className="size-4 text-muted-foreground/30" />
          )}
        </div>
      </button>

      {/* Investment rows */}
      {isOpen && (
        <div className="border-t border-border/8">
          {items.map((inv, idx) => {
            const dotColor = TYPE_DOT_COLORS[inv.type] ?? "bg-gray-500";
            return (
              <div
                key={inv.investmentId}
                className={cn(
                  "group flex items-center gap-4 px-5 py-3.5 transition-colors hover:bg-muted/5",
                  idx < items.length - 1 && "border-b border-border/6",
                )}
              >
                {/* Type indicator */}
                <div className="flex size-8 shrink-0 items-center justify-center">
                  <div className={cn("size-2 rounded-full", dotColor)} />
                </div>

                {/* Name + meta */}
                <div className="min-w-0 flex-1">
                  <p className="truncate text-[13px] font-medium text-foreground/80 transition-colors group-hover:text-foreground">
                    {inv.name}
                  </p>
                  <div className="mt-0.5 flex flex-wrap items-center gap-1.5">
                    <span className="rounded bg-muted/25 px-1.5 py-[1px] text-[8px] font-bold uppercase tracking-wider text-muted-foreground/40">
                      {INVESTMENT_TYPE_LABELS[inv.type] ?? inv.type}
                    </span>
                    {inv.subtype && (
                      <span className="text-[9px] text-muted-foreground/30">
                        {inv.subtype}
                      </span>
                    )}
                    {inv.rateType && inv.rate != null && (
                      <span className="font-mono text-[9px] text-primary/40">
                        {inv.rateType} {inv.rate}%
                      </span>
                    )}
                  </div>
                </div>

                {/* Quantity */}
                {inv.quantity != null && inv.quantity > 0 && (
                  <div className="hidden text-right sm:block">
                    <p className="font-mono text-[11px] text-muted-foreground/40">
                      {inv.quantity.toLocaleString("pt-BR")}
                    </p>
                    <p className="text-[8px] uppercase tracking-wider text-muted-foreground/25">
                      cotas
                    </p>
                  </div>
                )}

                {/* Balance + profit */}
                <div className="w-28 shrink-0 text-right">
                  <p className="font-mono text-[13px] font-semibold text-foreground/85">
                    {formatCurrency(inv.balance)}
                  </p>
                  {inv.amountProfit != null && inv.amountProfit !== 0 && (
                    <p
                      className={cn(
                        "mt-0.5 font-mono text-[10px] font-semibold",
                        inv.amountProfit >= 0 ? "text-profit/60" : "text-loss/60",
                      )}
                    >
                      {inv.amountProfit >= 0 ? "+" : ""}
                      {formatCurrency(inv.amountProfit)}
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export function InvestmentsList({ investments, isLoading, error }: InvestmentsListProps) {
  if (isLoading) return <ListSkeleton />;

  if (error) {
    return (
      <div className="rounded-xl border border-loss/20 bg-loss/5 px-5 py-4 text-sm text-loss/80">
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

  // Sort groups by total balance descending
  const sortedGroups = Object.entries(grouped).sort(
    ([, a], [, b]) =>
      b.reduce((s, i) => s + i.balance, 0) - a.reduce((s, i) => s + i.balance, 0),
  );

  return (
    <section className="space-y-4">
      {sortedGroups.map(([institution, items], idx) => (
        <InstitutionGroup
          key={institution}
          institution={institution}
          items={items}
          defaultOpen={idx < 3}
        />
      ))}
    </section>
  );
}
