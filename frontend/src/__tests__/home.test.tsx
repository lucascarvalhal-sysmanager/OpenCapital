import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import Home from "@/app/page";

describe("Home Page", () => {
  it("renders the dashboard heading", () => {
    render(<Home />);
    expect(screen.getByText("Dashboard")).toBeInTheDocument();
  });

  it("renders placeholder cards", () => {
    render(<Home />);
    expect(screen.getByText("Carteira")).toBeInTheDocument();
    expect(screen.getByText("Performance")).toBeInTheDocument();
    expect(screen.getByText("Agentes IA")).toBeInTheDocument();
  });
});
