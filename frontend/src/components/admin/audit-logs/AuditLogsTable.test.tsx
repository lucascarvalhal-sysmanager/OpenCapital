import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AuditLogsTable } from "./AuditLogsTable";

describe("AuditLogsTable", () => {
  it("renderiza linhas de log", () => {
    const html = renderToStaticMarkup(
      <AuditLogsTable
        logs={[
          {
            id: "log-1",
            timestamp: "2026-03-07T10:00:00+00:00",
            agent_id: "agent-a",
            agent_name: "Scout IA",
            user_id: "user-1",
            user_name: "Lucas",
            request_id: "req-1",
            action: "agent.invoke",
            status: "success",
          },
        ]}
      />
    );

    expect(html).toContain("Scout IA");
    expect(html).toContain("agent-a");
    expect(html).toContain("Lucas");
    expect(html).toContain("req-1");
    expect(html).toContain("agent.invoke");
  });

  it("renderiza estado vazio", () => {
    const html = renderToStaticMarkup(<AuditLogsTable logs={[]} />);
    expect(html).toContain("Nenhum log encontrado");
  });
});
