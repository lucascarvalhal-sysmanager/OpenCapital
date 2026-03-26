"use client";

import { Loader2, Monitor, Smartphone, Trash2 } from "lucide-react";
import { useState } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useDevices } from "@/hooks/use-devices";
import { apiRequest } from "@/lib/api-client";
import { cn } from "@/lib/utils";

function DeviceIcon({ name, isCurrent }: { name: string; isCurrent: boolean }) {
  const isMobile = /iPhone|iPad|Android/i.test(name);
  const Icon = isMobile ? Smartphone : Monitor;
  return (
    <div className={cn(
      "flex size-9 shrink-0 items-center justify-center rounded-lg",
      isCurrent ? "bg-signal-green/10" : "bg-primary/8",
    )}>
      <Icon className={cn("size-4", isCurrent ? "text-signal-green" : "text-primary/70")} />
    </div>
  );
}

function formatDate(dateStr: string): string {
  if (!dateStr) return "";
  try {
    return new Date(dateStr).toLocaleDateString("pt-BR", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return dateStr;
  }
}

export function DeviceListSection() {
  const { devices, total, maxAllowed, isLoading, error, reload } = useDevices();
  const [revoking, setRevoking] = useState<string | null>(null);
  const [revokeError, setRevokeError] = useState<string | null>(null);

  async function handleRevoke(deviceId: string) {
    if (!confirm("Tem certeza que deseja revogar este dispositivo?")) return;
    setRevoking(deviceId);
    setRevokeError(null);
    try {
      await apiRequest(`/api/v1/users/me/devices/${deviceId}`, { method: "DELETE" });
      reload();
    } catch (e) {
      setRevokeError(e instanceof Error ? e.message : "Erro ao revogar dispositivo");
    } finally {
      setRevoking(null);
    }
  }

  return (
    <Card
      id="devices"
      className="animate-capital-reveal border-border/40"
      style={{ animationDelay: "350ms" }}
    >
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="flex size-7 items-center justify-center rounded-lg bg-primary/10">
              <Monitor className="size-3.5 text-primary" />
            </div>
            <CardTitle className="text-data">Dispositivos</CardTitle>
          </div>
          <span className="rounded-full border border-border/30 px-2.5 py-0.5 font-mono text-[11px] text-muted-foreground/60">
            {total}/{maxAllowed}
          </span>
        </div>
      </CardHeader>
      <CardContent className="space-y-2">
        {isLoading && (
          <div className="flex justify-center py-8">
            <Loader2 className="size-5 animate-spin text-muted-foreground/40" />
          </div>
        )}

        {error && (
          <p className="py-4 text-center text-[12px] text-loss/70">{error}</p>
        )}

        {!isLoading && !error && devices.length === 0 && (
          <p className="py-6 text-center text-[13px] text-muted-foreground/40">
            Nenhum dispositivo registrado.
          </p>
        )}

        {devices.map((d, i) => (
          <div
            key={d.device_id}
            className={cn(
              "group flex items-center justify-between rounded-lg border px-4 py-3 transition-all duration-200",
              d.is_current
                ? "border-signal-green/20 bg-signal-green/[0.03]"
                : "border-border/20 bg-transparent hover:border-border/40 hover:bg-primary/[0.02]",
            )}
            style={{ animationDelay: `${400 + i * 60}ms` }}
          >
            <div className="flex items-center gap-3">
              <DeviceIcon name={d.device_name} isCurrent={d.is_current} />
              <div>
                <div className="flex items-center gap-2">
                  <p className="text-[13px] font-medium text-foreground">{d.device_name}</p>
                  {d.is_current && (
                    <span className="rounded-full bg-signal-green/10 px-2 py-0.5 text-[10px] font-semibold tracking-wide text-signal-green">
                      ATUAL
                    </span>
                  )}
                </div>
                <p className="text-[11px] text-muted-foreground/50">
                  {formatDate(d.last_seen_at)}
                </p>
              </div>
            </div>

            {!d.is_current && (
              <button
                onClick={() => handleRevoke(d.device_id)}
                disabled={revoking === d.device_id}
                className={cn(
                  "flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[11px] font-medium transition-all duration-200",
                  revoking === d.device_id
                    ? "cursor-not-allowed text-muted-foreground/30"
                    : "text-muted-foreground/40 opacity-0 group-hover:opacity-100 hover:bg-loss/10 hover:text-loss",
                )}
              >
                {revoking === d.device_id ? (
                  <Loader2 className="size-3 animate-spin" />
                ) : (
                  <Trash2 className="size-3" />
                )}
                Revogar
              </button>
            )}
          </div>
        ))}

        {revokeError && (
          <p className="mt-2 rounded-lg border border-loss/20 bg-loss/5 px-3 py-2 text-center text-[12px] text-loss/90">
            {revokeError}
          </p>
        )}
      </CardContent>
    </Card>
  );
}
