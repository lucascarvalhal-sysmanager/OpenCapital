import type { AdminAuditLog } from "./types";

type AuditLogsTableProps = {
  logs: AdminAuditLog[];
};

export function AuditLogsTable({ logs }: AuditLogsTableProps) {
  if (logs.length === 0) {
    return <p className="text-data text-muted-foreground">Nenhum log encontrado para os filtros informados.</p>;
  }

  return (
    <div className="overflow-x-auto rounded-md border">
      <table className="w-full text-left text-data">
        <thead className="bg-muted/50">
          <tr>
            <th className="px-3 py-2 font-medium">Timestamp</th>
            <th className="px-3 py-2 font-medium">Agent</th>
            <th className="px-3 py-2 font-medium">User</th>
            <th className="px-3 py-2 font-medium">Action</th>
            <th className="px-3 py-2 font-medium">Request ID</th>
            <th className="px-3 py-2 font-medium">Status</th>
          </tr>
        </thead>
        <tbody>
          {logs.map((item) => (
            <tr key={item.id} className="border-t">
              <td className="px-3 py-2">{item.timestamp || "-"}</td>
              <td className="px-3 py-2">
                <div className="flex flex-col">
                  <span>{item.agent_name || "-"}</span>
                  <span className="text-caption text-muted-foreground">{item.agent_id || "-"}</span>
                </div>
              </td>
              <td className="px-3 py-2">
                <div className="flex flex-col">
                  <span>{item.user_name || "-"}</span>
                  <span className="text-caption text-muted-foreground">{item.user_id || "-"}</span>
                </div>
              </td>
              <td className="px-3 py-2">{item.action || "-"}</td>
              <td className="px-3 py-2">{item.request_id || "-"}</td>
              <td className="px-3 py-2">{item.status || "-"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
