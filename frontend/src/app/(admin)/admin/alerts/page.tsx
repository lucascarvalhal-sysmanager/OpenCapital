"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  Check,
  Loader2,
  Settings,
} from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { AdminPageShell } from "@/components/admin/admin-page-shell";
import { apiRequest } from "@/lib/api-client";
import { cn } from "@/lib/utils";

/* ---------- Types ---------- */

type AlertRecord = {
  id: string;
  metric_key: string;
  severity: "warning" | "critical";
  current_value: number;
  threshold_value: number;
  operator: string;
  message: string;
  triggered_at: string;
  status: "active" | "acknowledged";
  acknowledged_by: string | null;
  acknowledged_at: string | null;
};

type AlertsResponse = {
  alerts: AlertRecord[];
  pagination: {
    page: number;
    page_size: number;
    total: number;
    total_pages: number;
    has_next: boolean;
  };
};

type ThresholdConfig = {
  operator: string;
  value: number;
  severity: string;
  enabled: boolean;
};

type AlertConfigResponse = {
  thresholds: Record<string, ThresholdConfig>;
};

/* ---------- Constants ---------- */

const STATUS_FILTERS = [
  { value: "all", label: "Todos" },
  { value: "active", label: "Ativos" },
  { value: "acknowledged", label: "Tratados" },
] as const;

const METRIC_LABELS: Record<string, string> = {
  churn: "Churn",
  engagement: "Engajamento",
  mrr_change: "Variacao MRR",
  subscribers_change: "Variacao Assinantes",
};

const OPERATOR_LABELS: Record<string, string> = {
  gt: "maior que",
  lt: "menor que",
};

/* ---------- Skeleton ---------- */

function AlertCardSkeleton() {
  return (
    <div className="animate-pulse rounded-xl border border-border/40 bg-card/40 p-4">
      <div className="flex items-start gap-3">
        <div className="size-8 rounded-lg bg-muted/50" />
        <div className="flex-1 space-y-2">
          <div className="h-4 w-32 rounded bg-muted/50" />
          <div className="h-3 w-48 rounded bg-muted/50" />
          <div className="h-3 w-24 rounded bg-muted/50" />
        </div>
      </div>
    </div>
  );
}

/* ---------- Component ---------- */

export default function AdminAlertsPage() {
  const [alerts, setAlerts] = useState<AlertRecord[]>([]);
  const [pagination, setPagination] = useState({ page: 1, total_pages: 1, total: 0, has_next: false });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState("all");
  const [page, setPage] = useState(1);
  const [acknowledging, setAcknowledging] = useState<string | null>(null);

  const loadAlerts = useCallback(async (p: number, status: string) => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await apiRequest<AlertsResponse>(
        `/api/v1/admin/alerts?page=${p}&page_size=20&status=${status}`
      );
      setAlerts(data.alerts);
      setPagination(data.pagination);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar alertas");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAlerts(page, statusFilter);
  }, [loadAlerts, page, statusFilter]);

  async function handleAcknowledge(alertId: string) {
    setAcknowledging(alertId);
    try {
      await apiRequest(`/api/v1/admin/alerts/${alertId}/acknowledge`, { method: "PATCH" });
      // Reload
      await loadAlerts(page, statusFilter);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao tratar alerta");
    } finally {
      setAcknowledging(null);
    }
  }

  function handleStatusChange(status: string) {
    setStatusFilter(status);
    setPage(1);
  }

  const activeCount = alerts.filter((a) => a.status === "active").length;

  return (
    <AdminPageShell
      overline="Central de"
      title="Alertas"
      titleAccent="Criticos"
      subtitle="Monitore metricas fora dos limites e tome acao."
      icon={<AlertTriangle className="size-5" />}
      error={error}
    >
      <div className="space-y-6">
        {/* Controls */}
        <div className="flex items-center justify-between gap-4">
          <div className="flex gap-2">
            {STATUS_FILTERS.map((sf) => (
              <Button
                key={sf.value}
                variant={statusFilter === sf.value ? "default" : "outline"}
                size="sm"
                onClick={() => handleStatusChange(sf.value)}
              >
                {sf.label}
              </Button>
            ))}
          </div>
          <ThresholdConfigDialog />
        </div>

        {/* Active alerts summary */}
        {!isLoading && statusFilter !== "acknowledged" && activeCount > 0 && (
          <div role="alert" className="rounded-lg border border-red-500/30 bg-red-500/5 p-4">
            <div className="flex items-center gap-2">
              <AlertTriangle className="size-4 text-red-400" />
              <span className="text-sm font-medium text-red-300">
                {activeCount} alerta{activeCount > 1 ? "s" : ""} ativo{activeCount > 1 ? "s" : ""} requer{activeCount > 1 ? "em" : ""} atencao
              </span>
            </div>
          </div>
        )}

        {/* Alert list */}
        <div className="space-y-3">
          {isLoading ? (
            Array.from({ length: 3 }).map((_, i) => <AlertCardSkeleton key={i} />)
          ) : alerts.length === 0 ? (
            <div className="py-12 text-center text-muted-foreground">
              <AlertTriangle className="mx-auto mb-3 size-8 text-muted-foreground/30" />
              <p>Nenhum alerta encontrado.</p>
              <p className="mt-1 text-sm text-muted-foreground/60">
                {statusFilter === "active"
                  ? "Todas as metricas estao dentro dos limites."
                  : "Nenhum alerta no historico para este filtro."}
              </p>
            </div>
          ) : (
            alerts.map((alert) => (
              <AlertCard
                key={alert.id}
                alert={alert}
                onAcknowledge={handleAcknowledge}
                isAcknowledging={acknowledging === alert.id}
              />
            ))
          )}
        </div>

        {/* Pagination */}
        {!isLoading && pagination.total_pages > 1 && (
          <div className="flex items-center justify-between">
            <Button
              variant="outline"
              size="sm"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
            >
              Anterior
            </Button>
            <span className="text-sm text-muted-foreground">
              Pagina {page} de {pagination.total_pages}
            </span>
            <Button
              variant="outline"
              size="sm"
              disabled={!pagination.has_next}
              onClick={() => setPage((p) => p + 1)}
            >
              Proxima
            </Button>
          </div>
        )}
      </div>
    </AdminPageShell>
  );
}

/* ---------- Alert Card ---------- */

function AlertCard({
  alert,
  onAcknowledge,
  isAcknowledging,
}: {
  alert: AlertRecord;
  onAcknowledge: (id: string) => void;
  isAcknowledging: boolean;
}) {
  const isCritical = alert.severity === "critical";
  const isActive = alert.status === "active";

  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-xl border p-4 transition-colors",
        isActive && isCritical && "border-red-500/40 bg-red-500/5",
        isActive && !isCritical && "border-amber-500/40 bg-amber-500/5",
        !isActive && "border-border/40 bg-card/40 opacity-60",
      )}
    >
      <div className="flex items-start gap-3">
        <div
          className={cn(
            "flex size-8 items-center justify-center rounded-lg",
            isCritical ? "bg-red-500/10 text-red-400" : "bg-amber-500/10 text-amber-400",
          )}
        >
          <AlertTriangle className="size-4" />
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="font-medium">
              {METRIC_LABELS[alert.metric_key] ?? alert.metric_key}
            </span>
            <span
              className={cn(
                "rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider",
                isCritical
                  ? "bg-red-500/20 text-red-400"
                  : "bg-amber-500/20 text-amber-400",
              )}
            >
              {isCritical ? "Critico" : "Atencao"}
            </span>
            {!isActive && (
              <span className="rounded-full bg-emerald-500/20 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-400">
                Tratado
              </span>
            )}
          </div>

          <p className="mt-1 text-sm text-muted-foreground">{alert.message}</p>

          <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground/60">
            <span>
              Valor: <strong className="text-foreground">{alert.current_value.toFixed(1)}</strong>
            </span>
            <span>
              Limite: {OPERATOR_LABELS[alert.operator] ?? alert.operator}{" "}
              <strong>{Math.abs(alert.threshold_value).toFixed(1)}</strong>
            </span>
            <span>
              {new Date(alert.triggered_at).toLocaleString("pt-BR", {
                day: "2-digit",
                month: "2-digit",
                year: "2-digit",
                hour: "2-digit",
                minute: "2-digit",
              })}
            </span>
            {alert.acknowledged_at && (
              <span>
                Tratado em{" "}
                {new Date(alert.acknowledged_at).toLocaleString("pt-BR", {
                  day: "2-digit",
                  month: "2-digit",
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </span>
            )}
          </div>
        </div>

        {isActive && (
          <Button
            variant="outline"
            size="sm"
            className="shrink-0"
            disabled={isAcknowledging}
            onClick={() => onAcknowledge(alert.id)}
          >
            {isAcknowledging ? (
              <Loader2 className="size-3.5 animate-spin" />
            ) : (
              <Check className="size-3.5" />
            )}
            <span className="ml-1.5">Tratar</span>
          </Button>
        )}
      </div>
    </div>
  );
}

/* ---------- Threshold Config Dialog ---------- */

function ThresholdConfigDialog() {
  const [open, setOpen] = useState(false);
  const [config, setConfig] = useState<Record<string, ThresholdConfig> | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);

  async function loadConfig() {
    setIsLoading(true);
    try {
      const data = await apiRequest<AlertConfigResponse>("/api/v1/admin/alerts/config");
      setConfig(data.thresholds);
    } catch {
      // ignore
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    if (open) {
      void loadConfig();
    }
  }, [open]);

  async function handleSave() {
    if (!config) return;
    setIsSaving(true);
    try {
      await apiRequest("/api/v1/admin/alerts/config", {
        method: "PUT",
        body: JSON.stringify({ thresholds: config }),
      });
      setOpen(false);
    } catch {
      // ignore
    } finally {
      setIsSaving(false);
    }
  }

  function updateThreshold(key: string, field: keyof ThresholdConfig, value: string | boolean) {
    if (!config) return;
    setConfig({
      ...config,
      [key]: {
        ...config[key],
        [field]: field === "value" ? parseFloat(value as string) || 0 : value,
      },
    });
  }

  return (
    <>
      <Button variant="outline" size="sm" onClick={() => setOpen(true)}>
        <Settings className="mr-1.5 size-3.5" />
        Configurar limites
      </Button>
      <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Configuracao de Limites</DialogTitle>
        </DialogHeader>

        {isLoading ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="size-6 animate-spin text-muted-foreground" />
          </div>
        ) : config ? (
          <div className="space-y-4">
            {Object.entries(config).map(([key, threshold]) => (
              <Card key={key} className="border-border/40 bg-card/60">
                <CardContent className="pt-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">{METRIC_LABELS[key] ?? key}</span>
                    <label className="flex items-center gap-2 text-xs text-muted-foreground">
                      <input
                        type="checkbox"
                        checked={threshold.enabled}
                        onChange={(e) => updateThreshold(key, "enabled", e.target.checked)}
                        className="rounded"
                      />
                      Habilitado
                    </label>
                  </div>
                  <div className="mt-2 flex items-center gap-2">
                    <span className="text-xs text-muted-foreground">
                      {OPERATOR_LABELS[threshold.operator] ?? threshold.operator}
                    </span>
                    <Input
                      type="number"
                      value={threshold.value}
                      onChange={(e) => updateThreshold(key, "value", e.target.value)}
                      className="h-8 w-24"
                      step="0.1"
                    />
                    <span
                      className={cn(
                        "rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase",
                        threshold.severity === "critical"
                          ? "bg-red-500/20 text-red-400"
                          : "bg-amber-500/20 text-amber-400",
                      )}
                    >
                      {threshold.severity === "critical" ? "Critico" : "Atencao"}
                    </span>
                  </div>
                </CardContent>
              </Card>
            ))}
            <div className="flex justify-end gap-2">
              <Button variant="outline" size="sm" onClick={() => setOpen(false)}>
                Cancelar
              </Button>
              <Button size="sm" disabled={isSaving} onClick={handleSave}>
                {isSaving ? <Loader2 className="mr-1.5 size-3.5 animate-spin" /> : null}
                Salvar
              </Button>
            </div>
          </div>
        ) : null}
      </DialogContent>
    </Dialog>
    </>
  );
}
