import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

import { AuditLogsFilters } from "./AuditLogsFilters";

describe("AuditLogsFilters", () => {
  it("renderiza campos e botoes", () => {
    const html = renderToStaticMarkup(
      <AuditLogsFilters
        agentId="agent-a"
        userId="user-1"
        requestId="req-1"
        action="agent.invoke"
        dateFrom=""
        dateTo=""
        onAgentIdChange={vi.fn()}
        onUserIdChange={vi.fn()}
        onRequestIdChange={vi.fn()}
        onActionChange={vi.fn()}
        onDateFromChange={vi.fn()}
        onDateToChange={vi.fn()}
        onApply={vi.fn()}
        onReset={vi.fn()}
      />
    );

    expect(html).toContain("Aplicar filtros");
    expect(html).toContain("Limpar");
    expect(html).toContain("agent-a");
    expect(html).toContain("agent.invoke");
  });
});
