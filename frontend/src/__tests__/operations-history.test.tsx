import { describe, expect, it, vi, beforeEach } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import { OperationsHistory } from "@/components/operations-history";

const getTraderOperationsMock = vi.fn();
const getTraderOperationsCsvMock = vi.fn();

vi.mock("@/lib/operations", () => ({
  getTraderOperations: (...args: unknown[]) => getTraderOperationsMock(...args),
  getTraderOperationsCsv: (...args: unknown[]) => getTraderOperationsCsvMock(...args),
}));

function renderWithQuery(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe("operations history", () => {
  beforeEach(() => {
    getTraderOperationsMock.mockReset();
    getTraderOperationsCsvMock.mockReset();

    getTraderOperationsMock.mockResolvedValue({
      items: [
        {
          id: 1,
          userId: 1,
          date: "2026-03-01T14:00:00Z",
          asset: "PETR4",
          market: "b3",
          type: "compra",
          entry: 30.5,
          exit: 31.1,
          result: 120,
          agentResponsible: "Agente Tecnico",
          agentRecommendation: "Compra no rompimento",
        },
      ],
      page: 1,
      pageSize: 10,
      total: 1,
      totalPages: 1,
    });
  });

  it("renders operations table and recommendation", async () => {
    renderWithQuery(<OperationsHistory />);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Historico de Operacoes" })).toBeInTheDocument();
      expect(screen.getByText("PETR4")).toBeInTheDocument();
      expect(screen.getByText("Agente Tecnico")).toBeInTheDocument();
      expect(screen.getByText("Compra no rompimento")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Filtrar" })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Exportar CSV" })).toBeInTheDocument();
    });
  });

  it("applies filter and sort interactions", async () => {
    renderWithQuery(<OperationsHistory />);

    await waitFor(() => {
      expect(getTraderOperationsMock).toHaveBeenCalledWith(
        expect.objectContaining({ sortBy: "date", sortOrder: "desc", page: 1 })
      );
    });

    const ativoInput = await screen.findByLabelText("Ativo");
    fireEvent.change(ativoInput, {
      target: { value: "BTCUSDT" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Filtrar" }));

    await waitFor(() => {
      expect(getTraderOperationsMock).toHaveBeenLastCalledWith(
        expect.objectContaining({ asset: "BTCUSDT", page: 1 })
      );
    });

    const sortAtivoButton = await screen.findByRole("button", { name: "Ativo" });
    fireEvent.click(sortAtivoButton);
    await waitFor(() => {
      expect(getTraderOperationsMock).toHaveBeenLastCalledWith(
        expect.objectContaining({ sortBy: "asset", sortOrder: "asc" })
      );
    });
  });

  it("exports csv using current query", async () => {
    const clickSpy = vi.fn();
    const createObjectURLSpy = vi.spyOn(URL, "createObjectURL").mockReturnValue("blob:url");
    const revokeObjectURLSpy = vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => undefined);
    getTraderOperationsCsvMock.mockResolvedValue({
      fileName: "operations-20260304.csv",
      contentType: "text/csv; charset=utf-8",
      content: "date,asset\n2026-03-01T14:00:00Z,PETR4\n",
    });

    const originalCreateElement = document.createElement.bind(document);
    const createElement = vi.spyOn(document, "createElement");
    createElement.mockImplementation((tagName: string) => {
      if (tagName === "a") {
        return { href: "", download: "", click: clickSpy } as unknown as HTMLElement;
      }
      return originalCreateElement(tagName);
    });

    renderWithQuery(<OperationsHistory />);

    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Exportar CSV" })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Exportar CSV" }));

    await waitFor(() => {
      expect(getTraderOperationsCsvMock).toHaveBeenCalled();
      expect(clickSpy).toHaveBeenCalled();
      expect(createObjectURLSpy).toHaveBeenCalled();
      expect(revokeObjectURLSpy).toHaveBeenCalledWith("blob:url");
    });

    createElement.mockRestore();
    createObjectURLSpy.mockRestore();
    revokeObjectURLSpy.mockRestore();
  });
});
