"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Building2,
  Loader2,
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
  { label: string; variant: "default" | "secondary" | "destructive" | "outline" }
> = {
  connected: { label: "Conectado", variant: "default" },
  updating: { label: "Sincronizando", variant: "secondary" },
  error: { label: "Erro", variant: "destructive" },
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

  const isPageLoading = itemsLoading && investmentsLoading;
  const hasItems = items.length > 0;
  const hasInvestments = investments.length > 0;

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">
            Investimentos
          </h1>
          <p className="text-sm text-muted-foreground">
            Acompanhe seus investimentos consolidados de todas as
            instituicoes.
          </p>
        </div>
        <PluggyConnectButton
          onItemConnected={() => {
            void loadItems();
            reloadInvestments();
          }}
        />
      </div>

      {/* Sync indicator */}
      {hasItems && (
        <SyncIndicator items={items} onSyncComplete={handleSyncComplete} />
      )}

      {/* Error banner */}
      {itemsError && (
        <div className="rounded-lg border border-destructive/30 bg-destructive/5 px-4 py-3 text-sm text-destructive">
          {itemsError}
        </div>
      )}

      {/* Empty state — no items connected */}
      {!isPageLoading && !hasItems && !itemsError && (
        <div className="flex flex-col items-center gap-4 rounded-xl border border-dashed py-16 text-center">
          <div className="rounded-full bg-muted p-4">
            <Wallet className="size-8 text-muted-foreground" />
          </div>
          <div>
            <p className="font-medium">Nenhuma instituicao conectada</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Conecte sua primeira instituicao para acompanhar seus
              investimentos.
            </p>
          </div>
          <PluggyConnectButton
            onItemConnected={() => {
              void loadItems();
              reloadInvestments();
            }}
          />
        </div>
      )}

      {/* Portfolio summary */}
      {hasItems && (
        <PortfolioSummary
          data={summary}
          isLoading={isSummaryLoading}
          error={summaryError}
        />
      )}

      {/* Investments list */}
      {hasItems && (
        <InvestmentsList
          investments={investments}
          isLoading={investmentsLoading}
          error={investmentsError}
        />
      )}

      {/* Transaction history */}
      {(hasInvestments || isTransactionsLoading) && hasItems && (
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
      )}

      {/* Connected institutions */}
      {hasItems && (
        <section className="space-y-4">
          <div className="flex items-center gap-3">
            <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
              <Building2 className="size-3.5 text-primary" />
            </div>
            <h2 className="text-[15px] tracking-tight text-foreground/80">
              Conexoes
            </h2>
            <div className="h-px flex-1 bg-gradient-to-r from-border/15 to-transparent" />
          </div>

          <div className="space-y-3">
            {items.map((item) => {
              const cfg =
                STATUS_CONFIG[item.status] ?? STATUS_CONFIG.connected;
              const isDisconnecting = disconnecting === item.item_id;

              return (
                <div
                  key={item.item_id}
                  className={cn(
                    "flex items-center gap-4 rounded-xl border p-4 transition-colors",
                    item.status === "error" &&
                      "border-destructive/30 bg-destructive/5",
                  )}
                >
                  <div className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-muted">
                    {item.institution_logo ? (
                      <img
                        src={item.institution_logo}
                        alt={item.institution_name}
                        className="size-6 object-contain"
                      />
                    ) : (
                      <Building2 className="size-5 text-muted-foreground" />
                    )}
                  </div>

                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium">
                      {item.institution_name}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {item.last_sync_at
                        ? `Ultima sync: ${formatItemDate(item.last_sync_at)}`
                        : `Conectado em ${formatItemDate(item.connected_at)}`}
                    </p>
                    {item.error_message && (
                      <p className="mt-1 text-xs text-destructive">
                        {item.error_message}
                      </p>
                    )}
                  </div>

                  <Badge variant={cfg.variant}>
                    {item.status === "updating" && (
                      <RefreshCw
                        className="size-3 animate-spin"
                        data-icon="inline-start"
                      />
                    )}
                    {cfg.label}
                  </Badge>

                  <Button
                    variant="ghost"
                    size="icon-sm"
                    disabled={isDisconnecting}
                    onClick={() => setConfirmDisconnect(item)}
                    title="Desconectar"
                  >
                    {isDisconnecting ? (
                      <Loader2 className="size-4 animate-spin" />
                    ) : (
                      <Unplug className="size-4 text-muted-foreground" />
                    )}
                  </Button>
                </div>
              );
            })}
          </div>
        </section>
      )}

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
    </div>
  );
}
