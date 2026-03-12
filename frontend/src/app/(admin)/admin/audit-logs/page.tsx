"use client";

import { useCallback, useEffect, useState } from "react";
import { BarChart3, ScrollText } from "lucide-react";

import { AdminPageShell } from "@/components/admin/admin-page-shell";
import { AuditLogsFilters } from "@/components/admin/audit-logs/AuditLogsFilters";
import { AuditMetricsDashboard } from "@/components/admin/audit-logs/AuditMetricsDashboard";
import { AuditLogsTable } from "@/components/admin/audit-logs/AuditLogsTable";
import type { AdminAuditLog, AdminAuditLogsResponse } from "@/components/admin/audit-logs/types";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { apiRequest } from "@/lib/api-client";

function toIsoOrEmpty(datetimeLocal: string): string {
  if (!datetimeLocal) return "";
  const date = new Date(datetimeLocal);
  if (Number.isNaN(date.getTime())) return "";
  return date.toISOString();
}

export default function AdminAuditLogsPage() {
  const [logs, setLogs] = useState<AdminAuditLog[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);
  const [totalPages, setTotalPages] = useState(1);

  const [agentId, setAgentId] = useState("");
  const [userId, setUserId] = useState("");
  const [requestId, setRequestId] = useState("");
  const [action, setAction] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const loadLogs = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      params.set("page", String(page));
      params.set("page_size", String(pageSize));
      if (agentId.trim()) params.set("agent_id", agentId.trim());
      if (userId.trim()) params.set("user_id", userId.trim());
      if (requestId.trim()) params.set("request_id", requestId.trim());
      if (action.trim()) params.set("action", action.trim());
      const fromIso = toIsoOrEmpty(dateFrom);
      const toIso = toIsoOrEmpty(dateTo);
      if (fromIso) params.set("date_from", fromIso);
      if (toIso) params.set("date_to", toIso);

      const data = await apiRequest<AdminAuditLogsResponse>(`/api/v1/admin/audit-logs?${params.toString()}`);
      setLogs(data.logs ?? []);
      setTotalPages(data.pagination?.total_pages ?? 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar logs");
    } finally {
      setIsLoading(false);
    }
  }, [action, agentId, dateFrom, dateTo, page, pageSize, requestId, userId]);

  useEffect(() => {
    void loadLogs();
  }, [loadLogs]);

  return (
    <AdminPageShell
      overline="Auditoria"
      title="Audit"
      titleAccent="Logs"
      subtitle="Visualize logs de execucao dos agentes com filtros administrativos."
      icon={<ScrollText className="size-5" />}
      error={error}
    >
      <Tabs defaultValue="logs">
        <TabsList variant="line">
          <TabsTrigger value="logs">
            <ScrollText className="size-4" />
            Logs
          </TabsTrigger>
          <TabsTrigger value="metrics">
            <BarChart3 className="size-4" />
            Metricas
          </TabsTrigger>
        </TabsList>

        <TabsContent value="logs" className="space-y-6">
          <AuditLogsFilters
            agentId={agentId}
            userId={userId}
            requestId={requestId}
            action={action}
            dateFrom={dateFrom}
            dateTo={dateTo}
            isLoading={isLoading}
            onAgentIdChange={setAgentId}
            onUserIdChange={setUserId}
            onRequestIdChange={setRequestId}
            onActionChange={setAction}
            onDateFromChange={setDateFrom}
            onDateToChange={setDateTo}
            onApply={() => {
              setPage(1);
              void loadLogs();
            }}
            onReset={() => {
              setAgentId("");
              setUserId("");
              setRequestId("");
              setAction("");
              setDateFrom("");
              setDateTo("");
              setPage(1);
            }}
          />

          {isLoading ? <p className="text-data text-muted-foreground">Carregando logs...</p> : <AuditLogsTable logs={logs} />}

          <div className="flex items-center justify-between">
            <p className="text-caption text-muted-foreground">
              Pagina {page} de {totalPages}
            </p>
            <div className="flex gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={page <= 1 || isLoading}
                onClick={() => setPage((prev) => Math.max(1, prev - 1))}
              >
                Anterior
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={page >= totalPages || isLoading}
                onClick={() => setPage((prev) => prev + 1)}
              >
                Proxima
              </Button>
            </div>
          </div>
        </TabsContent>

        <TabsContent value="metrics">
          <AuditMetricsDashboard />
        </TabsContent>
      </Tabs>
    </AdminPageShell>
  );
}
