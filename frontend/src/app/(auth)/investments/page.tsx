"use client";

import { useCallback, useEffect, useState } from "react";
import {
  ArrowDownUp,
  Briefcase,
  Building2,
  Link2,
  Loader2,
  Plus,
  RefreshCw,
  Trash2,
  Unplug,
  Wallet,
} from "lucide-react";

import { apiRequest } from "@/lib/api-client";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { PluggyConnectButton } from "@/components/pluggy/PluggyConnectButton";
import { PortfolioSummary } from "@/components/investments/PortfolioSummary";
import { InvestmentsList } from "@/components/investments/InvestmentsList";
import { TransactionHistory } from "@/components/investments/TransactionHistory";
import { SyncIndicator } from "@/components/investments/SyncIndicator";
import { useInvestments } from "@/hooks/use-investments";

type PluggyItem = {
  item_id: string;
  institution_name: string;
  institution_logo: string | null;
  connector_id: number;
  status: "connected" | "updating" | "error" | "disconnected";
  pluggy_status: string | null;
  connected_at: string;
  last_sync_at: string | null;
  error_message: string | null;
};

const STATUS_CONFIG: Record<
  string,
  { label: string; color: string; bg: string; dot: string }
> = {
  connected: {
    label: "Conectado",
    color: "text-profit/70",
    bg: "bg-profit/8",
    dot: "bg-profit animate-pulse-green",
  },
  updating: {
    label: "Sincronizando",
    color: "text-info/70",
    bg: "bg-info/8",
    dot: "bg-info animate-pulse",
  },
  error: {
    label: "Erro",
    color: "text-loss/70",
    bg: "bg-loss/8",
    dot: "bg-loss",
  },
};

function formatItemDate(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/* ─── Section Header ─── */

function SectionHeader({
  icon: Icon,
  title,
  trailing,
}: {
  icon: typeof Wallet;
  title: string;
  trailing?: React.ReactNode;
}) {
  return (
    <div className="flex items-center gap-3">
      <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
        <Icon className="size-3.5 text-primary" />
      </div>
      <h2 className="text-[15px] tracking-tight text-foreground/80">
        {title}
      </h2>
      <div className="h-px flex-1 bg-gradient-to-r from-border/15 to-transparent" />
      {trailing}
    </div>
  );
}

/* ─── Empty State ─── */

function EmptyState({ onConnect }: { onConnect: () => void }) {
  return (
    <div className="relative flex flex-col items-center gap-6 overflow-hidden rounded-2xl border border-dashed border-border/15 py-20 text-center">
      {/* Decorative background */}
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-primary/[0.02] via-transparent to-transparent" />
      <div className="pointer-events-none absolute left-1/2 top-1/2 size-64 -translate-x-1/2 -translate-y-1/2 rounded-full bg-primary/[0.03] blur-3xl" />

      <div className="relative rounded-2xl border border-border/15 bg-card p-5 shadow-lg shadow-primary/5">
        <Wallet className="size-8 text-primary/40" />
      </div>

      <div className="relative space-y-2">
        <p className="text-[16px] font-semibold tracking-tight text-foreground/80">
          Conecte seus investimentos
        </p>
        <p className="mx-auto max-w-sm text-[13px] leading-relaxed text-muted-foreground/50">
          Vincule suas instituicoes financeiras para visualizar seus investimentos
          consolidados em tempo real.
        </p>
      </div>

      <PluggyConnectButton onItemConnected={onConnect} />
    </div>
  );
}

/* ─── Page ─── */

export default function InvestmentsPage() {
  const [items, setItems] = useState<PluggyItem[]>([]);
  const [itemsLoading, setItemsLoading] = useState(true);
  const [itemsError, setItemsError] = useState<string | null>(null);
  const [disconnecting, setDisconnecting] = useState<string | null>(null);
  const [confirmDisconnect, setConfirmDisconnect] = useState<PluggyItem | null>(
    null,
  );

  const {
    investments,
    isLoading: investmentsLoading,
    error: investmentsError,
    transactions,
    isTransactionsLoading,
    transactionsError,
    txnPeriod,
    txnItemId,
    summary,
    isSummaryLoading,
    summaryError,
    setTxnPeriod,
    setTxnItemId,
    reload: reloadInvestments,
  } = useInvestments();

  const loadItems = useCallback(async () => {
    setItemsLoading(true);
    setItemsError(null);
    try {
      const data = await apiRequest<{ items: PluggyItem[] }>(
        "/api/v1/pluggy/items",
      );
      setItems(data.items);
    } catch {
      setItemsError("Erro ao carregar conexoes.");
    } finally {
      setItemsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadItems();
  }, [loadItems]);

  const handleDisconnect = async () => {
    if (!confirmDisconnect) return;
    const itemId = confirmDisconnect.item_id;
    setConfirmDisconnect(null);
    setDisconnecting(itemId);
    try {
      await apiRequest(`/api/v1/pluggy/items/${itemId}`, {
        method: "DELETE",
      });
      await loadItems();
      reloadInvestments();
    } catch {
      setItemsError("Erro ao desconectar instituicao.");
    } finally {
      setDisconnecting(null);
    }
  };

  const handleSyncComplete = () => {
    void loadItems();
    reloadInvestments();
  };

  const handleNewConnection = () => {
    void loadItems();
    reloadInvestments();
  };

  const isPageLoading = itemsLoading && investmentsLoading;
  const hasItems = items.length > 0;
  const hasInvestments = investments.length > 0;

  return (
    <main className="texture-dot-grid min-h-screen">
      <div className="mx-auto max-w-5xl space-y-8 px-4 py-8 sm:px-6">
        {/* ═══ HERO HEADER ═══ */}
        <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <div className="flex items-center gap-2.5">
              <div className="flex size-9 items-center justify-center rounded-xl bg-gradient-to-br from-primary/20 to-primary/5">
                <Wallet className="size-4.5 text-primary" />
              </div>
              <div>
                <p className="text-[9px] font-bold uppercase tracking-[0.2em] text-muted-foreground/40">
                  Open Finance
                </p>
                <h1 className="text-[22px] font-bold tracking-tight text-foreground">
                  Investimentos
                </h1>
              </div>
            </div>
          </div>

          {hasItems && (
            <div className="flex items-center gap-3">
              <SyncIndicator items={items} onSyncComplete={handleSyncComplete} />
              <PluggyConnectButton onItemConnected={handleNewConnection} />
            </div>
          )}
        </header>

        {/* Error banner */}
        {itemsError && (
          <div className="rounded-xl border border-loss/20 bg-loss/5 px-5 py-3.5 text-[13px] text-loss/80">
            {itemsError}
          </div>
        )}

        {/* Loading state */}
        {isPageLoading && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-28 w-full rounded-2xl" />
              ))}
            </div>
            <Skeleton className="h-64 w-full rounded-2xl" />
          </div>
        )}

        {/* Empty state */}
        {!isPageLoading && !hasItems && !itemsError && (
          <EmptyState onConnect={handleNewConnection} />
        )}

        {/* ═══ PORTFOLIO SUMMARY ═══ */}
        {hasItems && (
          <PortfolioSummary
            data={summary}
            isLoading={isSummaryLoading}
            error={summaryError}
          />
        )}

        {/* ═══ INVESTMENTS LIST ═══ */}
        {hasItems && (investmentsLoading || hasInvestments) && (
          <>
            <SectionHeader icon={Briefcase} title="Posicoes por Instituicao" />
            <InvestmentsList
              investments={investments}
              isLoading={investmentsLoading}
              error={investmentsError}
            />
          </>
        )}

        {/* ═══ TRANSACTION HISTORY ═══ */}
        {(hasInvestments || isTransactionsLoading) && hasItems && (
          <>
            <div className="space-y-[3px]">
              <div className="h-px bg-primary/8" />
              <div className="h-px bg-border/6" />
            </div>

            <SectionHeader
              icon={ArrowDownUp}
              title="Historico de Transacoes"
            />
            <TransactionHistory
              transactions={transactions}
              isLoading={isTransactionsLoading}
              error={transactionsError}
              period={txnPeriod}
              selectedItemId={txnItemId}
              items={items.map((i) => ({
                item_id: i.item_id,
                institution_name: i.institution_name,
              }))}
              onPeriodChange={setTxnPeriod}
              onItemChange={setTxnItemId}
            />
          </>
        )}

        {/* ═══ CONNECTIONS ═══ */}
        {hasItems && (
          <>
            <div className="space-y-[3px]">
              <div className="h-px bg-primary/8" />
              <div className="h-px bg-border/6" />
            </div>

            <SectionHeader
              icon={Link2}
              title="Conexoes"
              trailing={
                <span className="rounded-md bg-primary/8 px-2 py-0.5 font-mono text-[9px] font-bold uppercase tracking-wider text-primary/50">
                  {items.length} {items.length === 1 ? "ativa" : "ativas"}
                </span>
              }
            />

            <div className="grid gap-3 sm:grid-cols-2">
              {items.map((item) => {
                const cfg =
                  STATUS_CONFIG[item.status] ?? STATUS_CONFIG.connected;
                const isDisconnecting = disconnecting === item.item_id;

                return (
                  <div
                    key={item.item_id}
                    className={cn(
                      "group relative overflow-hidden rounded-2xl border border-border/10 bg-card transition-all hover:border-border/20",
                      item.status === "error" && "border-loss/15",
                    )}
                  >
                    {/* Top accent line */}
                    <div
                      className={cn(
                        "absolute inset-x-0 top-0 h-[2px] opacity-50",
                        item.status === "connected" && "bg-profit",
                        item.status === "updating" && "bg-info",
                        item.status === "error" && "bg-loss",
                      )}
                    />

                    <div className="flex items-center gap-4 p-5">
                      {/* Logo */}
                      <div className="flex size-12 shrink-0 items-center justify-center rounded-xl border border-border/15 bg-gradient-to-br from-muted/40 to-muted/10">
                        {item.institution_logo ? (
                          /* eslint-disable-next-line @next/next/no-img-element */
                          <img
                            src={item.institution_logo}
                            alt={item.institution_name}
                            className="size-7 object-contain"
                          />
                        ) : (
                          <Building2 className="size-5 text-muted-foreground/50" />
                        )}
                      </div>

                      {/* Info */}
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-[14px] font-semibold tracking-tight text-foreground/85">
                          {item.institution_name}
                        </p>
                        <p className="mt-0.5 font-mono text-[10px] text-muted-foreground/35">
                          {item.last_sync_at
                            ? formatItemDate(item.last_sync_at)
                            : `Conectado ${formatItemDate(item.connected_at)}`}
                        </p>
                        {item.error_message && (
                          <p className="mt-1 text-[10px] text-loss/60">
                            {item.error_message}
                          </p>
                        )}
                      </div>

                      {/* Status + Actions */}
                      <div className="flex items-center gap-2">
                        <span
                          className={cn(
                            "flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-[9px] font-bold uppercase tracking-wider",
                            cfg.bg, cfg.color,
                          )}
                        >
                          <span className={cn("size-1.5 rounded-full", cfg.dot)} />
                          {item.status === "updating" && (
                            <RefreshCw className="size-2.5 animate-spin" />
                          )}
                          {cfg.label}
                        </span>

                        <button
                          type="button"
                          disabled={isDisconnecting}
                          onClick={() => setConfirmDisconnect(item)}
                          className="rounded-lg border border-border/10 p-2 text-muted-foreground/30 transition-all hover:border-loss/20 hover:bg-loss/5 hover:text-loss/60 disabled:opacity-30"
                          title="Desconectar"
                        >
                          {isDisconnecting ? (
                            <Loader2 className="size-3.5 animate-spin" />
                          ) : (
                            <Unplug className="size-3.5" />
                          )}
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}

              {/* Add new connection card */}
              <div className="flex items-center justify-center rounded-2xl border border-dashed border-border/10 p-5 transition-colors hover:border-primary/15 hover:bg-primary/[0.02]">
                <PluggyConnectButton onItemConnected={handleNewConnection} />
              </div>
            </div>
          </>
        )}

        {/* ═══ FOOTER ═══ */}
        <footer className="flex items-center justify-between border-t border-border/8 py-5">
          <span className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground/15">
            Pluggy Open Finance
          </span>
          <div className="flex items-center gap-2">
            <span className="inline-block size-1 rounded-full bg-profit/30 animate-pulse-green" />
            <span className="font-mono text-[10px] text-muted-foreground/15">
              Dados criptografados
            </span>
          </div>
        </footer>
      </div>

      {/* Disconnect confirmation dialog */}
      <Dialog
        open={!!confirmDisconnect}
        onOpenChange={(open) => !open && setConfirmDisconnect(null)}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Desconectar instituicao</DialogTitle>
            <DialogDescription>
              Tem certeza que deseja desconectar{" "}
              <strong>{confirmDisconnect?.institution_name}</strong>? Os dados
              historicos serao mantidos, mas novas sincronizacoes serao
              interrompidas.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setConfirmDisconnect(null)}
            >
              Cancelar
            </Button>
            <Button variant="destructive" onClick={handleDisconnect}>
              <Trash2 className="size-4" data-icon="inline-start" />
              Desconectar
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </main>
  );
}
