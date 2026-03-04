import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import { TraderProgressCard } from "@/components/trader-progress-card";

const getTraderProgressMock = vi.fn();

vi.mock("@/lib/gamification", () => ({
  getTraderProgress: (...args: unknown[]) => getTraderProgressMock(...args),
}));

function renderWithQuery(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  const rendered = render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
  return { ...rendered, queryClient };
}

describe("trader progress card", () => {
  beforeEach(() => {
    getTraderProgressMock.mockReset();
  });

  it("renders rank, xp and accessible progressbar", async () => {
    getTraderProgressMock.mockResolvedValue({
      userId: 1,
      currentRank: "Analista",
      xpTotal: 740,
      nextRank: "Estrategista",
      nextRankXp: 1200,
      xpToNextRank: 460,
      progressPercent: 38,
    });

    renderWithQuery(<TraderProgressCard />);

    await waitFor(() => {
      expect(screen.getByText("Progressao do Trader")).toBeInTheDocument();
      expect(screen.getByText("Analista")).toBeInTheDocument();
      expect(screen.getByText("740")).toBeInTheDocument();
      const bar = screen.getByRole("progressbar", {
        name: "Progresso para o proximo rank",
      });
      expect(bar).toHaveAttribute("aria-valuemin", "0");
      expect(bar).toHaveAttribute("aria-valuemax", "100");
      expect(bar).toHaveAttribute("aria-valuenow", "38");
    });
  });

  it("shows rank-up notification only after rank transition", async () => {
    getTraderProgressMock
      .mockResolvedValueOnce({
        userId: 1,
        currentRank: "Trader",
        xpTotal: 450,
        nextRank: "Analista",
        nextRankXp: 500,
        xpToNextRank: 50,
        progressPercent: 90,
      })
      .mockResolvedValueOnce({
        userId: 1,
        currentRank: "Analista",
        xpTotal: 520,
        nextRank: "Estrategista",
        nextRankXp: 1200,
        xpToNextRank: 680,
        progressPercent: 3,
      });

    const { queryClient } = renderWithQuery(<TraderProgressCard />);

    await waitFor(() => {
      expect(screen.getByText("Trader")).toBeInTheDocument();
    });
    expect(screen.queryByText(/Parabens! Voce subiu para o rank/)).not.toBeInTheDocument();

    await queryClient.invalidateQueries({ queryKey: ["trader-progress"] });

    await waitFor(() => {
      expect(screen.getByText("Analista")).toBeInTheDocument();
      expect(
        screen.getByText("Parabens! Voce subiu para o rank Analista.")
      ).toBeInTheDocument();
    });
  });
});
