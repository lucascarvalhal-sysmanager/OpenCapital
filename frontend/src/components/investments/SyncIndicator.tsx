"use client";

import { useState } from "react";
import { Loader2, RefreshCw, Wifi } from "lucide-react";

import { apiRequest, ApiError } from "../../lib/api-client";
import { formatDateTime } from "../../lib/investments";
import { cn } from "../../lib/utils";

type PluggyItem = {
  item_id: string;
  institution_name: string;
  last_sync_at: string | null;
  status: string;
};

type SyncIndicatorProps = {
  items: PluggyItem[];
  onSyncComplete: () => void;
};

export function SyncIndicator({ items, onSyncComplete }: SyncIndicatorProps) {
  const [syncing, setSyncing] = useState(false);
  const [syncError, setSyncError] = useState<string | null>(null);

  const latestSync = items.reduce<string | null>((latest, item) => {
    if (!item.last_sync_at) return latest;
    if (!latest) return item.last_sync_at;
    return item.last_sync_at > latest ? item.last_sync_at : latest;
  }, null);

  async function handleSyncAll() {
    setSyncing(true);
    setSyncError(null);
    let hasError = false;

    for (const item of items) {
      if (item.status === "disconnected" || item.status === "updating") continue;
      try {
        await apiRequest(`/api/v1/pluggy/items/${item.item_id}/sync`, {
          method: "POST",
        });
      } catch (err) {
        if (err instanceof ApiError && err.status === 429) {
          continue;
        }
        hasError = true;
      }
    }

    if (hasError) {
      setSyncError("Alguns itens nao puderam ser sincronizados.");
    }

    setSyncing(false);
    onSyncComplete();
  }

  if (items.length === 0) return null;

  return (
    <div className="flex flex-wrap items-center gap-4 rounded-xl border border-border/8 bg-card/50 px-4 py-2.5">
      <div className="flex items-center gap-2">
        <div className="relative">
          <Wifi className="size-3.5 text-profit/50" />
          <span className="absolute -right-0.5 -top-0.5 size-1.5 rounded-full bg-profit animate-pulse-green" />
        </div>
        <span className="text-[11px] text-muted-foreground/50">
          {latestSync
            ? formatDateTime(latestSync)
            : "Nunca sincronizado"}
        </span>
      </div>

      <button
        type="button"
        disabled={syncing}
        onClick={handleSyncAll}
        className={cn(
          "flex items-center gap-1.5 rounded-lg border border-border/15 bg-card px-3 py-1.5 text-[10px] font-medium uppercase tracking-wider text-muted-foreground/50 transition-all hover:border-primary/20 hover:text-primary/70 disabled:opacity-40",
        )}
      >
        {syncing ? (
          <Loader2 className="size-3 animate-spin" />
        ) : (
          <RefreshCw className="size-3" />
        )}
        Sincronizar
      </button>

      {syncError && (
        <span className="text-[10px] text-loss/60">{syncError}</span>
      )}
    </div>
  );
}
