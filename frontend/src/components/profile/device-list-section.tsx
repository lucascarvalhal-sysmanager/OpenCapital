"use client";

import { Loader2, Monitor, Smartphone, Trash2 } from "lucide-react";
import { useState } from "react";

import { apiRequest } from "@/lib/api-client";
import { cn } from "@/lib/utils";
import { useDevices } from "@/hooks/use-devices";

function DeviceIcon({ name }: { name: string }) {
  const isMobile = /iPhone|iPad|Android/i.test(name);
  return isMobile ? <Smartphone className="size-5 text-white/30" /> : <Monitor className="size-5 text-white/30" />;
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
    <div id="devices" className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-6">
      <div className="mb-4 flex items-center justify-between">
        <h3 className="text-[15px] font-medium text-white">
          Dispositivos autorizados ({total}/{maxAllowed})
        </h3>
      </div>

      {isLoading && (
        <div className="flex justify-center py-6">
          <Loader2 className="size-5 animate-spin text-white/30" />
        </div>
      )}

      {error && (
        <p className="py-4 text-center text-[13px] text-loss/70">{error}</p>
      )}

      {!isLoading && !error && devices.length === 0 && (
        <p className="py-4 text-center text-[13px] text-white/30">Nenhum dispositivo registrado.</p>
      )}

      <div className="space-y-3">
        {devices.map((d) => (
          <div
            key={d.device_id}
            className="flex items-center justify-between rounded-lg border border-white/[0.04] bg-white/[0.02] px-4 py-3"
          >
            <div className="flex items-center gap-3">
              <DeviceIcon name={d.device_name} />
              <div>
                <div className="flex items-center gap-2">
                  <p className="text-[14px] font-medium text-white/80">{d.device_name}</p>
                  {d.is_current && (
                    <span className="rounded-full bg-signal-green/10 px-2 py-0.5 text-[10px] font-medium text-signal-green">
                      Este dispositivo
                    </span>
                  )}
                </div>
                <p className="text-[12px] text-white/30">
                  Ultimo acesso: {formatDate(d.last_seen_at)}
                </p>
              </div>
            </div>

            {!d.is_current && (
              <button
                onClick={() => handleRevoke(d.device_id)}
                disabled={revoking === d.device_id}
                className={cn(
                  "flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] transition-colors",
                  revoking === d.device_id
                    ? "cursor-not-allowed text-white/20"
                    : "text-loss/60 hover:bg-loss/10 hover:text-loss/80",
                )}
              >
                {revoking === d.device_id ? (
                  <Loader2 className="size-3.5 animate-spin" />
                ) : (
                  <Trash2 className="size-3.5" />
                )}
                Revogar
              </button>
            )}
          </div>
        ))}
      </div>

      {revokeError && (
        <p className="mt-3 text-center text-[12px] text-loss/70">{revokeError}</p>
      )}
    </div>
  );
}
