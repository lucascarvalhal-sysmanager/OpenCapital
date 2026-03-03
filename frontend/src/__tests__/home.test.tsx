import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import Home from "@/app/page";

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>
  );
}

describe("Home Page", () => {
  it("renders the dashboard heading", () => {
    renderWithProviders(<Home />);
    expect(screen.getByText("Dashboard")).toBeInTheDocument();
  });

  it("renders placeholder cards", () => {
    renderWithProviders(<Home />);
    expect(screen.getByText("Carteira")).toBeInTheDocument();
    expect(screen.getByText("Performance")).toBeInTheDocument();
    expect(screen.getByText("Agentes IA")).toBeInTheDocument();
  });
});
