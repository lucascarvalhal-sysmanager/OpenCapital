import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import { AgentRegistry } from "@/components/agent-registry";

const getAgentsRegistryMock = vi.fn();

vi.mock("@/lib/agents", () => ({
  getAgentsRegistry: (...args: unknown[]) => getAgentsRegistryMock(...args),
}));

function renderWithQuery(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe("agent registry", () => {
  it("renders active and inactive agents with expected actions", async () => {
    getAgentsRegistryMock.mockResolvedValue({
      items: [
        {
          id: 1,
          name: "Agente A",
          description: "Descricao A",
          status: "active",
          actionLabel: "Analisar ativo",
          markets: ["b3", "indice"],
        },
        {
          id: 2,
          name: "Agente B",
          description: "Descricao B",
          status: "inactive",
          actionLabel: "Em breve",
          markets: ["cripto"],
        },
      ],
    });

    renderWithQuery(<AgentRegistry />);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Ecossistema de Agentes" })).toBeInTheDocument();
      expect(screen.getByRole("article", { name: "Agente A" })).toBeInTheDocument();
      expect(screen.getByRole("article", { name: "Agente B" })).toBeInTheDocument();
      expect(screen.getByRole("link", { name: "Analisar ativo" })).toHaveAttribute(
        "href",
        "/trader/agents/chat?agent=Agente%20A"
      );
      expect(screen.getByRole("button", { name: "Em breve" })).toBeDisabled();
    });
  });
});
