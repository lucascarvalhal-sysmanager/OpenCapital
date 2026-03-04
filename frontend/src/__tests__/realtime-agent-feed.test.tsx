import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";

import { RealtimeAgentFeed } from "@/components/realtime-agent-feed";

const connectAgentRealtimeMock = vi.fn();

vi.mock("@/lib/realtime", () => ({
  connectAgentRealtime: (...args: unknown[]) => connectAgentRealtimeMock(...args),
}));

describe("realtime agent feed", () => {
  it("shows status indicator and receives live message", async () => {
    connectAgentRealtimeMock.mockImplementation(({ onStatus, onMessage }) => {
      onStatus("connected");
      onMessage({
        type: "agent_update",
        timestamp: "2026-03-04T12:00:00Z",
        data: {
          userId: 1,
          status: "connected",
          recommendation: "Atualizacao em tempo real #1",
          result: "pending",
        },
      });
      return () => undefined;
    });

    render(<RealtimeAgentFeed />);
    expect(screen.getByRole("status")).toHaveTextContent("Conectado");
    expect(screen.getByRole("log")).toHaveTextContent("Atualizacao em tempo real #1");
  });
});
