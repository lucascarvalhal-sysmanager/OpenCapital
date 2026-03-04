import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import { PerformanceDashboard } from "@/components/performance-dashboard";

const getDashboardPerformanceMock = vi.fn();

vi.mock("@/lib/dashboard", () => ({
  getDashboardPerformance: (...args: unknown[]) => getDashboardPerformanceMock(...args),
}));

function renderWithQuery(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe("performance dashboard", () => {
  it("renders metrics and chart note", async () => {
    getDashboardPerformanceMock.mockResolvedValue({
      userId: 1,
      period: "30d",
      portfolioVsCdi: [
        { date: "2026-03-01", portfolioValue: 100000, cdiValue: 100000 },
        { date: "2026-03-02", portfolioValue: 100250, cdiValue: 100120 },
      ],
      accuracyRate: 72.4,
      pnlAbsolute: 250,
      pnlPercent: 0.25,
    });

    renderWithQuery(<PerformanceDashboard />);

    await waitFor(() => {
      expect(screen.getByText("Acertividade")).toBeInTheDocument();
      expect(screen.getByText("72.4%")).toBeInTheDocument();
      expect(screen.getByText(/Linha verde: carteira/)).toBeInTheDocument();
    });
  });

  it("changes period and refetches", async () => {
    getDashboardPerformanceMock.mockImplementation(async (period: "7d" | "30d" | "90d" | "all") => ({
      userId: 1,
      period,
      portfolioVsCdi: [
        { date: "2026-03-01", portfolioValue: 100000, cdiValue: 100000 },
        { date: "2026-03-02", portfolioValue: 100250, cdiValue: 100120 },
      ],
      accuracyRate: 72.4,
      pnlAbsolute: 250,
      pnlPercent: 0.25,
    }));

    renderWithQuery(<PerformanceDashboard />);

    await waitFor(() => {
      expect(getDashboardPerformanceMock).toHaveBeenCalledWith("30d");
    });

    const periodButton = await screen.findByRole("button", { name: "7d" });
    fireEvent.click(periodButton);
    await waitFor(() => {
      expect(getDashboardPerformanceMock).toHaveBeenCalledWith("7d");
    });
  });
});
