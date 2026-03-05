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
  it("renders the new student area header", () => {
    renderWithProviders(<Home />);
    expect(screen.getByText("FinanceAI")).toBeInTheDocument();
    expect(screen.getByText("Area do Aluno")).toBeInTheDocument();
  });

  it("renders ecosystem and journey sections", () => {
    renderWithProviders(<Home />);
    expect(screen.getByText("Ecossistema de IAs")).toBeInTheDocument();
    expect(screen.getByText("News IA")).toBeInTheDocument();
    expect(screen.getByText("Chart IA")).toBeInTheDocument();
    expect(screen.getByText("Missoes do dia")).toBeInTheDocument();
  });
});
