import { useCallback, useState } from "react";
import { Clock, Loader2, RefreshCw } from "lucide-react";

import { Button } from "../ui/button";
import { apiRequest, ApiError } from "../../lib/api-client";
import { formatDateTime } from "../../lib/investments";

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

  const handleSyncAll = useCallback(async () => {
    setSyncing(true);
    setSyncError(null);
    let hasError = false;

    for (const item of items) {
      if (item.status !== "connected") continue;
      try {
        await apiRequest(`/api/v1/pluggy/items/${item.item_id}/sync`, {
          method: "POST",
        });
      } catch (err) {
        if (err instanceof ApiError && err.status === 429) {
          // Rate limited — skip silently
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
  }, [items, onSyncComplete]);

  if (items.length === 0) return null;

  return (
    <div className="flex flex-wrap items-center gap-3">
      <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
        <Clock className="size-3" />
        <span>
          {latestSync
            ? `Atualizado em ${formatDateTime(latestSync)}`
            : "Nunca sincronizado"}
        </span>
      </div>

      <Button
        variant="outline"
        size="sm"
        disabled={syncing}
        onClick={handleSyncAll}
        className="h-7 gap-1.5 text-xs"
      >
        {syncing ? (
          <Loader2 className="size-3 animate-spin" />
        ) : (
          <RefreshCw className="size-3" />
        )}
        Atualizar agora
      </Button>

      {syncError && (
        <span className="text-xs text-destructive">{syncError}</span>
      )}
    </div>
  );
}
