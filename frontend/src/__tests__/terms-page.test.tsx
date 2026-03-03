import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";

import TermsPage from "@/app/terms/page";

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
  }),
}));

describe("terms page", () => {
  it("renders terms sections and acceptance checkboxes", () => {
    render(<TermsPage />);
    expect(screen.getByRole("heading", { name: "Aceite de Termos" })).toBeInTheDocument();
    expect(screen.getByLabelText("Li e aceito os Termos de Uso.")).toBeInTheDocument();
    expect(
      screen.getByLabelText("Li e consinto com a Politica de Privacidade (LGPD).")
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Aceitar e continuar" })).toBeInTheDocument();
  });
});
