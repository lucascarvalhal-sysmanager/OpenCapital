"use client";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

type AuditLogsFiltersProps = {
  agentId: string;
  userId: string;
  requestId: string;
  action: string;
  dateFrom: string;
  dateTo: string;
  isLoading?: boolean;
  onAgentIdChange: (value: string) => void;
  onUserIdChange: (value: string) => void;
  onRequestIdChange: (value: string) => void;
  onActionChange: (value: string) => void;
  onDateFromChange: (value: string) => void;
  onDateToChange: (value: string) => void;
  onApply: () => void;
  onReset: () => void;
};

export function AuditLogsFilters({
  agentId,
  userId,
  requestId,
  action,
  dateFrom,
  dateTo,
  isLoading = false,
  onAgentIdChange,
  onUserIdChange,
  onRequestIdChange,
  onActionChange,
  onDateFromChange,
  onDateToChange,
  onApply,
  onReset,
}: AuditLogsFiltersProps) {
  return (
    <div className="grid gap-3 rounded-md border p-4 md:grid-cols-3">
      <Input placeholder="agent_id" value={agentId} onChange={(e) => onAgentIdChange(e.target.value)} />
      <Input placeholder="user_id" value={userId} onChange={(e) => onUserIdChange(e.target.value)} />
      <Input placeholder="request_id" value={requestId} onChange={(e) => onRequestIdChange(e.target.value)} />
      <Input placeholder="action" value={action} onChange={(e) => onActionChange(e.target.value)} />
      <Input type="datetime-local" value={dateFrom} onChange={(e) => onDateFromChange(e.target.value)} />
      <Input type="datetime-local" value={dateTo} onChange={(e) => onDateToChange(e.target.value)} />

      <div className="md:col-span-3 flex gap-2">
        <Button type="button" onClick={onApply} disabled={isLoading}>
          Aplicar filtros
        </Button>
        <Button type="button" variant="outline" onClick={onReset} disabled={isLoading}>
          Limpar
        </Button>
      </div>
    </div>
  );
}
