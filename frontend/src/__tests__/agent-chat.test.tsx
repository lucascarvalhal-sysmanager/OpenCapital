import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import { AgentChat } from "@/components/agent-chat";

const getAgentsRegistryMock = vi.fn();
const invokeAgentMessageMock = vi.fn();

vi.mock("@/lib/agents", () => ({
  getAgentsRegistry: (...args: unknown[]) => getAgentsRegistryMock(...args),
  invokeAgentMessage: (...args: unknown[]) => invokeAgentMessageMock(...args),
}));

describe("agent chat", () => {
  it("starts session and sends message", async () => {
    getAgentsRegistryMock.mockResolvedValue({
      items: [
        {
          id: 1,
          name: "Agente de Recomendacao de Investimentos",
          description: "Desc",
          status: "active",
          actionLabel: "Conversar",
          markets: ["b3"],
        },
      ],
    });
    invokeAgentMessageMock.mockResolvedValue({
      agentName: "Agente de Recomendacao de Investimentos",
      status: "success",
      result: { text: "Sugestao: reduza risco em 10%" },
    });

    render(<AgentChat initialAgentName="Agente de Recomendacao de Investimentos" />);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Chat com Agente" })).toBeInTheDocument();
    });

    fireEvent.change(screen.getByPlaceholderText("Digite sua pergunta..."), {
      target: { value: "O que faco com meu portfolio hoje?" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Enviar mensagem" }));

    await waitFor(() => {
      expect(invokeAgentMessageMock).toHaveBeenCalledTimes(1);
      expect(screen.getByRole("log")).toHaveTextContent("Sugestao: reduza risco em 10%");
      expect(screen.getByText(/Sessao atual:/i)).toBeInTheDocument();
    });
  });
});
