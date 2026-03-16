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

const STATUS_CONFIG: Record<string, { label: string; variant: "default" | "secondary" | "destructive" | "outline" }> = {
  connected: { label: "Conectado", variant: "default" },
  updating: { label: "Sincronizando", variant: "secondary" },
  error: { label: "Erro", variant: "destructive" },
};

function formatDate(iso: string | null): string {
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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [disconnecting, setDisconnecting] = useState<string | null>(null);
  const [confirmDisconnect, setConfirmDisconnect] = useState<PluggyItem | null>(null);

  const loadItems = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiRequest<{ items: PluggyItem[] }>("/api/v1/pluggy/items");
      setItems(data.items);
    } catch {
      setError("Erro ao carregar conexoes.");
    } finally {
      setLoading(false);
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
      await apiRequest(`/api/v1/pluggy/items/${itemId}`, { method: "DELETE" });
      await loadItems();
    } catch {
      setError("Erro ao desconectar instituicao.");
    } finally {
      setDisconnecting(null);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Investimentos</h1>
          <p className="text-sm text-muted-foreground">
            Conecte suas contas de bancos e corretoras para acompanhar seus investimentos.
          </p>
        </div>
        <PluggyConnectButton onItemConnected={loadItems} />
      </div>

      {error && (
        <div className="rounded-lg border border-destructive/30 bg-destructive/5 px-4 py-3 text-sm text-destructive">
          {error}
        </div>
      )}

      {/* Loading skeleton */}
      {loading && (
        <div className="space-y-3">
          {[1, 2].map((i) => (
            <div key={i} className="flex items-center gap-4 rounded-xl border p-4">
              <Skeleton className="size-10 rounded-lg" />
              <div className="flex-1 space-y-2">
                <Skeleton className="h-4 w-40" />
                <Skeleton className="h-3 w-24" />
              </div>
              <Skeleton className="h-5 w-20" />
            </div>
          ))}
        </div>
      )}

      {/* Empty state */}
      {!loading && items.length === 0 && !error && (
        <div className="flex flex-col items-center gap-4 rounded-xl border border-dashed py-16 text-center">
          <div className="rounded-full bg-muted p-4">
            <Wallet className="size-8 text-muted-foreground" />
          </div>
          <div>
            <p className="font-medium">Nenhuma instituicao conectada</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Conecte sua primeira instituicao para acompanhar seus investimentos.
            </p>
          </div>
          <PluggyConnectButton onItemConnected={loadItems} />
        </div>
      )}

      {/* Items list */}
      {!loading && items.length > 0 && (
        <div className="space-y-3">
          {items.map((item) => {
            const cfg = STATUS_CONFIG[item.status] ?? STATUS_CONFIG.connected;
            const isDisconnecting = disconnecting === item.item_id;

            return (
              <div
                key={item.item_id}
                className={cn(
                  "flex items-center gap-4 rounded-xl border p-4 transition-colors",
                  item.status === "error" && "border-destructive/30 bg-destructive/5",
                )}
              >
                {/* Institution icon/logo */}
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

                {/* Info */}
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium">{item.institution_name}</p>
                  <p className="text-xs text-muted-foreground">
                    {item.last_sync_at
                      ? `Ultima sync: ${formatDate(item.last_sync_at)}`
                      : `Conectado em ${formatDate(item.connected_at)}`}
                  </p>
                  {item.error_message && (
                    <p className="mt-1 text-xs text-destructive">{item.error_message}</p>
                  )}
                </div>

                {/* Status badge */}
                <Badge variant={cfg.variant}>
                  {item.status === "updating" && (
                    <RefreshCw className="size-3 animate-spin" data-icon="inline-start" />
                  )}
                  {cfg.label}
                </Badge>

                {/* Disconnect button */}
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
            <Button variant="outline" onClick={() => setConfirmDisconnect(null)}>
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
